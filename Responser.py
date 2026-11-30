import json

class Responser:
    def __init__(self):
        with open('pattern-answers.json', 'r', encoding='utf-8') as file:
            self.pattern_answers = json.load(file)

    def get_response(self, intent_id):
        return self.pattern_answers.get(str(intent_id))