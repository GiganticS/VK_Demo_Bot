import pandas as pd
import torch
from torch.utils.data import Dataset
from transformers import AutoTokenizer

class IntentDataset(Dataset):
    def __init__(self, df, max_length, model_name="ai-forever/ruRoberta-large"):
        self.df = df
        self.tokenizer = AutoTokenizer.from_pretrained(model_name, local_files_only=True)
        self.max_length = max_length

    def __len__(self):
        return len(self.df)

    def __getitem__(self, item):
        text = self.df.iloc[item]['text']
        tokenized = self.tokenizer(text,
                                   max_length=self.max_length,
                                   truncation=True,
                                   padding='max_length',
                                   return_tensors='pt'
                                   )


        return {'input_ids' : torch.tensor(tokenized['input_ids'].flatten(), dtype=torch.long),
                'attention_mask' : torch.tensor(tokenized['attention_mask'].flatten(), dtype=torch.long),
                'labels' : torch.tensor(self.df['encoded_labels'].iloc[item], dtype=torch.long),
                'text' : text}