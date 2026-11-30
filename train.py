from dataset import IntentDataset
from model import Classifier

import json
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader
import pandas as pd
import torch
from sklearn.metrics import f1_score, classification_report

df = pd.read_csv('dataset.csv', delimiter=';')

with open('intents.json', 'r', encoding='utf-8') as file:
    intents = json.load(file)

df['encoded_labels'] = df['intent'].apply(lambda x: intents[x] if x in intents else 'Non')

print(df.groupby("encoded_labels")["text"].count())

df_train, df_test = train_test_split(df, test_size=0.2, stratify=df['encoded_labels'], random_state=42)

train_set = IntentDataset(df_train, 100)
test_set = IntentDataset(df_test, 100)

print(len(train_set))
print(len(test_set))

train_loader = DataLoader(train_set, batch_size=10, shuffle=True)
test_loader = DataLoader(test_set, batch_size=10, shuffle=False)

device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
print(device)

criterion = torch.nn.CrossEntropyLoss()
num_label = len(intents)

print(num_label)

model = Classifier(num_label).to(device)

optimizer = torch.optim.AdamW(model.parameters(), lr=2e-5, weight_decay=0.01)

model.train()
for epoch in range(5):
    total_loss = 0
    correct = 0
    total = 0

    for batch in train_loader:
        input_ids = batch['input_ids'].to(device)
        attention_mask = batch['attention_mask'].to(device)
        labels = batch['labels'].to(device)

        optimizer.zero_grad()
        output = model(input_ids, attention_mask)
        loss = criterion(output, labels)
        loss.backward()
        optimizer.step()
        prediction = torch.argmax(output, dim=1)
        correct += (prediction == labels).sum().item()
        total += labels.size(0)
        total_loss += loss.item()

    accuracy = correct / total
    avg_loss = total_loss / len(train_loader)

    print(
        f"Epoch {epoch + 1}: "
        f"loss={avg_loss:.4f}, "
        f"accuracy={accuracy:.4f}"
    )

def evaluate(model, test_loader, device):
    model.eval()

    all_predictions = []
    all_labels = []

    with torch.no_grad():
        for batch in test_loader:
            input_ids = batch['input_ids'].to(device)
            attention_mask = batch['attention_mask'].to(device)
            labels = batch['labels'].to(device)

            output = model(input_ids, attention_mask)

            predictions = torch.argmax(output, dim=1)

            all_predictions.extend(predictions.cpu().numpy())
            all_labels.extend(labels.cpu().numpy())

    accuracy = (torch.tensor(all_predictions) == torch.tensor(all_labels)).float().mean().item()

    macro_f1 = f1_score(
        all_labels,
        all_predictions,
        average='macro'
    )

    return accuracy, macro_f1, all_labels, all_predictions

val_accuracy, val_f1, all_labels, all_predictions = evaluate(
    model,
    test_loader,
    device
)

print(f"Val Accuracy: {val_accuracy:.4f}")
print(f"Val Macro F1: {val_f1:.4f}")

print(classification_report(
    all_labels,
    all_predictions,
    digits=4
))

torch.save(model.state_dict(), "model.pth")