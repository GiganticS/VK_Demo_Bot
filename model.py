import torch.nn as nn
from transformers import AutoModel

class Classifier(nn.Module):
    def __init__(self, num_label, model_name='ai-forever/ruRoberta-large'):
        super(Classifier, self).__init__()
        self.model = AutoModel.from_pretrained(model_name, local_files_only=True)
        self.dropout = nn.Dropout(0.2)
        self.classifier = nn.Linear(self.model.config.hidden_size, num_label)

    def forward(self, input_ids, attention_mask):
        outputs = self.model(input_ids=input_ids, attention_mask=attention_mask)
        pooled_output = outputs.last_hidden_state[:, 0, :]
        pooled_output = self.dropout(pooled_output)
        logits = self.classifier(pooled_output)
        return logits