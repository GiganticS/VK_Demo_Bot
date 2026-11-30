from inference import IntentPredictor
from vkbot import VKBot
from ticketmanager import TicketManager
from EmailSender import EmailSender

def main():
    ticket_manager = TicketManager()
    predictor = IntentPredictor()
    email_sender = EmailSender()
    bot = VKBot(predictor, ticket_manager, email_sender)

    bot.run()

if __name__ == "__main__":
    main()