from model import Classifier
from Responser import Responser

import json
from transformers import AutoTokenizer
import torch

class IntentPredictor:
    def __init__(self):

        with open('intents.json', 'r', encoding='utf-8') as file:
            intents = json.load(file)

        self.model_name = "ai-forever/ruRoberta-large"
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

        self.model = Classifier(len(intents)).to(self.device)
        self.model_state = torch.load('model.pth')
        self.model.load_state_dict(self.model_state)

        self.response_manager = Responser()

        self.tokenizer = AutoTokenizer.from_pretrained(self.model_name, local_files_only=True)

        self.model.eval()

    def predict(self, message):

        tokenized = self.tokenizer(message,
                              max_length=64,
                              truncation=True,
                              padding='max_length',
                              return_tensors='pt')

        input_ids = torch.tensor(tokenized['input_ids'].flatten(), dtype=torch.long)
        attention_mask = torch.tensor(tokenized['attention_mask'].flatten(), dtype=torch.long)

        with torch.inference_mode():
            output = self.model(input_ids.unsqueeze(0).to(self.device), attention_mask.unsqueeze(0).to(self.device))
            intent_id = torch.argmax(output, dim=1)
            print(output.max().detach().item())

        if output.max().detach().item() >= 6.5:
            return {"response" : self.response_manager.get_response(intent_id[0].detach().item()),
                    "intent_id" : intent_id[0].detach().item(),
                    "confidence" : output.max().detach().item()
                    }
        else:
            return 0