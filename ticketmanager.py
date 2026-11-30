from urllib.parse import urlparse

import json

class TicketManager:
    def __init__(self):
        with open("ticket_template.json", "r", encoding="utf-8") as f:
            templates = json.load(f)

        self.tickets = templates["tickets"]
        self.active_tickets = {}

    def get_template(self, ticket_id):
        return next((ticket for ticket in self.tickets if ticket["id"] == ticket_id),None)

    def start_ticket(self, user_id, ticket_id):
        if self.get_template(ticket_id) is not None:
            self.active_tickets[user_id] = {"ticket_id" : ticket_id,
                                            "current_field" : 0,
                                            "answers" : {}
            }
            return self.active_tickets[user_id]
        else:
            return 0

    def get_current_question(self, user_id):
        current_field = self.active_tickets[user_id]["current_field"]
        current_template = self.get_template(self.active_tickets[user_id]["ticket_id"])

        return current_template["fields"][current_field]["question"]

    def save_answer(self, user_id, answer):
        current_field = self.active_tickets[user_id]["current_field"]
        current_template = self.get_template(self.active_tickets[user_id]["ticket_id"])
        current_answer = current_template["fields"][current_field]["id"]

        self.active_tickets[user_id]["answers"][current_answer] = answer

        return self.active_tickets

    def next_question(self, user_id):
        current_field = self.active_tickets[user_id]["current_field"]
        self.active_tickets[user_id]["current_field"] = current_field+1

    def is_ticket_finished(self, user_id):
        current_template = self.get_template(self.active_tickets[user_id]["ticket_id"])
        current_field = self.active_tickets[user_id]["current_field"]

        if current_field >= len(current_template["fields"]):
            return True
        else:
            return False

    def finish_ticket(self, user_id):
        ticket = self.active_tickets[user_id]
        del self.active_tickets[user_id]
        return ticket

    def process_message(self, user_id, message):
        if user_id not in self.active_tickets:
            return None

        if message.strip().lower() == "пропустить":
            if self.can_skip_field(user_id):
                self.skip_field(user_id)
            else:
                return "Error"
        else:
            if self.validate_answer(user_id, message):
                self.save_answer(user_id, message)
                self.next_question(user_id)
            else:
                return "Error"

        is_ticket_finished = self.is_ticket_finished(user_id)

        if is_ticket_finished:
            return self.finish_ticket(user_id)
        else:
            return self.get_current_question(user_id)

    def can_skip_field(self, user_id):
        current_field = self.active_tickets[user_id]["current_field"]
        current_template = self.get_template(self.active_tickets[user_id]["ticket_id"])

        return not current_template["fields"][current_field]["required"]

    def skip_field(self, user_id):
        if self.can_skip_field(user_id) is False:
            return False
        else:
            current_field = self.active_tickets[user_id]["current_field"]
            current_template = self.get_template(self.active_tickets[user_id]["ticket_id"])
            field_id = current_template["fields"][current_field]["id"]
            self.active_tickets[user_id]["answers"][field_id] = None
            self.next_question(user_id)
            return True

    def validate_answer(self, user_id, answer):
        current_field = self.active_tickets[user_id]["current_field"]
        current_template = self.get_template(self.active_tickets[user_id]["ticket_id"])
        field_type = current_template["fields"][current_field]["type"]

        if field_type == "url":
            return self.is_valid_url(answer)

        elif field_type == "text":
            return bool(answer and answer.strip())

        else:
            return self.is_valid_url(answer) or bool(answer and answer.strip())

    def is_valid_url(self, answer):
        if not isinstance(answer, str) or not answer.strip():
            return False

        parsed = urlparse(answer)

        if parsed.scheme in ("https", "http") and parsed.netloc:
            return True
        else:
            return False

    def cancel_ticket(self, user_id):
        if user_id in self.active_tickets:
            del self.active_tickets[user_id]
            return True

        return False
