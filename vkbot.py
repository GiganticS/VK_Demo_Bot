import os
import vk_api
import json

from dotenv import load_dotenv
from vk_api.bot_longpoll import VkBotLongPoll, VkBotEventType
from vk_api.keyboard import VkKeyboard, VkKeyboardColor

from logger import InteractionLogger

class VKBot:

    def __init__(self, predictor, ticket_manager, email_sender):

        load_dotenv()

        token = os.getenv("VK_TOKEN")
        group_id = int(os.getenv("VK_GROUP_ID"))

        self.predictor = predictor
        self.ticket_manager = ticket_manager
        self.email_sender = email_sender

        self.vk_session = vk_api.VkApi(token=token)
        self.vk = self.vk_session.get_api()

        self.longpoll = VkBotLongPoll(
            self.vk_session,
            group_id
        )

        self.logger = InteractionLogger()

        self.pending_confirmations = {}

        with open("ticket_intents.json", "r", encoding="utf-8") as file:
            self.ticket_intents = json.load(file)

        self.intent_map = {
            0: "youtube-note",
            1: "release-transfer",
            2: "pfp-ym",
            3: "release-status",
            4: "call_bot",
            5: "presave-ym",
            6: "white-list"
        }

    def create_confirmation_keyboard(self, intent_id):

        config = self.ticket_intents[intent_id]
        buttons = self.ticket_intents[intent_id]["confirmation"]["buttons"]

        keyboard = VkKeyboard(inline=True)

        keyboard.add_callback_button(
            label=buttons["yes"],
            color=VkKeyboardColor.POSITIVE,
            payload={
                "action": "confirm_ticket",
                "answer": "yes",
                "intent_id": intent_id
            }
        )

        keyboard.add_callback_button(
            label=buttons["no"],
            color=VkKeyboardColor.NEGATIVE,
            payload={
                "action": "confirm_ticket",
                "answer": "no",
                "intent_id": intent_id
            }
        )

        return keyboard.get_keyboard()

    def run(self):

        print("Bot Started!")

        for event in self.longpoll.listen():

            # ==========================================
            # НОВОЕ СООБЩЕНИЕ
            # ==========================================

            if event.type == VkBotEventType.MESSAGE_NEW:

                obj = event.object["message"]

                user_id = obj["from_id"]
                peer_id = obj["peer_id"]
                text = obj.get("text", "").strip()

                # Игнорируем сообщения от сообществ
                if user_id < 0:
                    continue

                # ======================================
                # 1. ОЖИДАНИЕ ПОДТВЕРЖДЕНИЯ
                # ======================================

                if user_id in self.pending_confirmations:

                    if text.lower() == "отмена":

                        self.pending_confirmations.pop(user_id)

                        self.vk.messages.send(
                            peer_id=peer_id,
                            message="Подтверждение отменено.",
                            random_id=0
                        )

                    else:

                        self.vk.messages.send(
                            peer_id=peer_id,
                            message="Пожалуйста, выберите один из вариантов на кнопках.",
                            random_id=0
                        )

                    continue

                # ======================================
                # 2. АКТИВНАЯ ЗАЯВКА
                # ======================================

                if user_id in self.ticket_manager.active_tickets:

                    if text.lower() == "отмена":
                        self.ticket_manager.cancel_ticket(user_id)

                        self.vk.messages.send(
                            peer_id=peer_id,
                            message="Заявка отменена.",
                            random_id=0
                        )

                        continue

                    result = self.ticket_manager.process_message(
                        user_id,
                        text
                    )

                    # Заявка заполнена
                    if isinstance(result, dict):

                        try:

                            self.email_sender.send_email(result)

                            self.vk.messages.send(
                                peer_id=peer_id,
                                message="Спасибо! Ваша заявка успешно отправлена в службу поддержки.",
                                random_id=0
                            )

                        except Exception as e:

                            print(f"Email sending error: {e}")

                            self.vk.messages.send(
                                peer_id=peer_id,
                                message="Не удалось отправить заявку. Попробуйте позже.",
                                random_id=0
                            )

                    # Следующий вопрос
                    else:

                        self.vk.messages.send(
                            peer_id=peer_id,
                            message=str(result),
                            random_id=0
                        )

                    continue

                # ======================================
                # 3. КЛАССИФИКАЦИЯ
                # ======================================

                response_dict = self.predictor.predict(text)

                if not isinstance(response_dict, dict):
                    continue

                intent_id = response_dict.get("intent_id")
                confidence = response_dict.get("confidence")

                try:
                    intent_id = int(intent_id)
                except (TypeError, ValueError):

                    print(f"Invalid intent ID: {intent_id}")
                    continue

                # ======================================
                # 4. ПРЕОБРАЗОВАНИЕ ID В НАЗВАНИЕ
                # ======================================

                intent_name = self.intent_map.get(intent_id)

                print(f"Intent ID: {intent_id}")
                print(f"Intent name: {intent_name}")
                print(f"Confidence: {confidence}")

                if intent_name is None:
                    print(f"Intent mapping not found: {intent_id}")
                    continue

                # ======================================
                # 5. ПОЛУЧЕНИЕ КОНФИГУРАЦИИ JSON
                # ======================================

                ticket_config = self.ticket_intents.get(intent_name)

                if ticket_config is None:
                    print(f"Ticket config not found: {intent_name}")
                    continue

                confirmation_message = ticket_config["confirmation"]["message"]

                # ======================================
                # 6. ЛОГИРОВАНИЕ
                # ======================================

                self.logger.log_interaction(
                    user_id=user_id,
                    query=text,
                    intent=intent_name,
                    confidence=confidence,
                    response=confirmation_message
                )

                # ======================================
                # 7. СОХРАНЕНИЕ ОЖИДАНИЯ ПОДТВЕРЖДЕНИЯ
                # ======================================

                self.pending_confirmations[user_id] = {
                    "intent_id": intent_name,
                    "ticket_id": ticket_config["ticket_id"]
                }

                # ======================================
                # 8. ОТПРАВКА СООБЩЕНИЯ С КНОПКАМИ
                # ======================================

                keyboard = self.create_confirmation_keyboard(
                    intent_name
                )

                self.vk.messages.send(
                    peer_id=peer_id,
                    message=confirmation_message,
                    keyboard=keyboard,
                    random_id=0
                )

            # ==========================================
            # CALLBACK ОТ КНОПОК
            # ==========================================

            elif event.type == VkBotEventType.MESSAGE_EVENT:

                obj = event.object

                user_id = obj["user_id"]
                peer_id = obj["peer_id"]
                event_id = obj["event_id"]

                payload = obj.get("payload", {})

                if isinstance(payload, str):
                    payload = json.loads(payload)

                if payload.get("action") != "confirm_ticket":
                    continue

                # ======================================
                # 1. ПРОВЕРКА ОЖИДАНИЯ
                # ======================================

                pending = self.pending_confirmations.get(user_id)

                if pending is None:
                    self.vk.messages.sendMessageEventAnswer(
                        event_id=event_id,
                        user_id=user_id,
                        peer_id=peer_id,
                        event_data=json.dumps({
                            "type": "show_snackbar",
                            "text": "Подтверждение уже неактуально."
                        })
                    )

                    continue

                intent_name = pending["intent_id"]
                ticket_id = pending["ticket_id"]

                ticket_config = self.ticket_intents.get(intent_name)

                if ticket_config is None:
                    continue

                answer = payload.get("answer")

                # ======================================
                # 2. ПОДТВЕРЖДЕНИЕ ЗАЯВКИ
                # ======================================

                if answer == "yes":

                    self.pending_confirmations.pop(user_id)

                    self.ticket_manager.start_ticket(
                        user_id,
                        ticket_id
                    )

                    started_message = ticket_config["responses"]["started"]

                    question = self.ticket_manager.get_current_question(
                        user_id
                    )

                    self.vk.messages.send(
                        peer_id=peer_id,
                        message=f"{started_message}\n\n{question}",
                        random_id=0
                    )

                    snackbar_text = "Заявка начата."

                # ======================================
                # 3. ОТКАЗ ОТ ЗАЯВКИ
                # ======================================

                elif answer == "no":

                    self.pending_confirmations.pop(user_id)

                    cancelled_message = ticket_config["responses"]["cancelled"]

                    self.vk.messages.send(
                        peer_id=peer_id,
                        message=cancelled_message,
                        random_id=0
                    )

                    self.vk.messages.markAsUnreadConversation(
                        peer_id=peer_id
                    )

                    snackbar_text = "Подтверждение отменено."

                else:

                    snackbar_text = "Неизвестный вариант."

                # ======================================
                # 4. ОТВЕТ НА CALLBACK
                # ======================================

                self.vk.messages.sendMessageEventAnswer(
                    event_id=event_id,
                    user_id=user_id,
                    peer_id=peer_id,
                    event_data=json.dumps({
                        "type": "show_snackbar",
                        "text": snackbar_text
                    })
                )
