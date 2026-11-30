
import os
import re
import html
import smtplib

from dotenv import load_dotenv
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


class EmailSender:

    def __init__(self):

        load_dotenv()

        self.email_address = os.getenv("EMAIL_ADDRESS")
        self.email_password = os.getenv("EMAIL_PASSWORD")
        self.email_support = os.getenv("SUPPORT_EMAIL")

    # ==========================================
    # ФОРМАТИРОВАНИЕ НАЗВАНИЙ ПОЛЕЙ
    # ==========================================

    def format_field_name(self, field):

        return str(field).replace("_", " ").replace("-", " ").title()

    # ==========================================
    # ФОРМАТИРОВАНИЕ ЗНАЧЕНИЙ
    # ==========================================

    def format_value(self, value):

        if value is None or value == "":
            return None

        # Словари
        if isinstance(value, dict):

            items = ""

            for key, val in value.items():

                formatted_value = self.format_value(val)

                if formatted_value is None:
                    continue

                field_name = self.format_field_name(key)

                items += f"""
                    <li>
                        <b>{html.escape(field_name)}:</b>
                        {formatted_value}
                    </li>
                """

            return f"<ul>{items}</ul>" if items else None

        # Списки, кортежи и множества
        if isinstance(value, (list, tuple, set)):

            items = ""

            for item in value:

                formatted_item = self.format_value(item)

                if formatted_item is None:
                    continue

                items += f"<li>{formatted_item}</li>"

            return f"<ul>{items}</ul>" if items else None

        value = str(value)

        # Markdown-ссылки [название](https://example.com)
        pattern = r"\[(.*?)\]\((https?://[^\s)]+)\)"

        def replace_markdown_link(match):

            link_text = html.escape(match.group(1))
            url = html.escape(match.group(2), quote=True)

            return f'<a href="{url}">{link_text}</a>'

        value = re.sub(pattern, replace_markdown_link, value)

        # Обычные URL
        pattern = r"https?://[^\s<>]+"

        def replace_url(match):

            url = match.group(0)

            # Убираем знаки пунктуации в конце ссылки
            trailing = ""

            while url and url[-1] in ".,!?;:)":
                trailing = url[-1] + trailing
                url = url[:-1]

            safe_url = html.escape(url, quote=True)

            return (
                f'<a href="{safe_url}">{html.escape(url)}</a>'
                + html.escape(trailing)
            )

        # Не преобразуем URL внутри уже созданных HTML-ссылок
        parts = re.split(
            r'(<a href="[^"]*">.*?</a>)',
            value
        )

        for i in range(len(parts)):

            if not parts[i].startswith('<a href="'):
                parts[i] = re.sub(pattern, replace_url, parts[i])
                parts[i] = html.escape(parts[i]) if "<a href=" not in parts[i] else parts[i]

        return "".join(parts)

    # ==========================================
    # ФОРМИРОВАНИЕ HTML-ПИСЬМА
    # ==========================================

    def format_ticket_email(self, ticket):

        ticket_id = ticket.get("ticket_id", "Unknown")
        answers = ticket.get("answers", {})

        rows = ""

        for field, value in answers.items():

            formatted_value = self.format_value(value)

            if formatted_value is None:
                continue

            field_name = self.format_field_name(field)

            rows += f"""
                <tr>
                    <td style="
                        padding: 12px;
                        border-bottom: 1px solid #e5e5e5;
                        font-weight: bold;
                        width: 35%;
                        vertical-align: top;
                    ">
                        {html.escape(field_name)}
                    </td>

                    <td style="
                        padding: 12px;
                        border-bottom: 1px solid #e5e5e5;
                        vertical-align: top;
                    ">
                        {formatted_value}
                    </td>
                </tr>
            """

        if not rows:

            rows = """
                <tr>
                    <td colspan="2" style="padding: 12px;">
                        Нет заполненных ответов
                    </td>
                </tr>
            """

        return f"""
        <html>
        <body style="
            font-family: Arial, sans-serif;
            color: #333333;
            background-color: #f5f5f5;
            padding: 20px;
        ">

            <div style="
                max-width: 700px;
                margin: auto;
                background-color: #ffffff;
                padding: 25px;
                border-radius: 8px;
            ">

                <h2 style="margin-top: 0;">
                    Новая заявка Strada Music
                </h2>

                <p>
                    <b>Тип заявки:</b>
                    {html.escape(str(ticket_id))}
                </p>

                <h3>Ответы пользователя</h3>

                <table style="
                    width: 100%;
                    border-collapse: collapse;
                ">
                    {rows}
                </table>

                <p style="
                    color: #999999;
                    font-size: 12px;
                    margin-top: 25px;
                ">
                    Автоматическое уведомление Strada Music Support Bot.
                </p>

            </div>

        </body>
        </html>
        """

    # ==========================================
    # ОТПРАВКА EMAIL
    # ==========================================

    def send_email(self, ticket):

        email_body = self.format_ticket_email(ticket)

        msg = MIMEMultipart("alternative")

        msg["Subject"] = f"Новая заявка: {ticket.get('ticket_id', 'Unknown')}"
        msg["From"] = self.email_address
        msg["To"] = self.email_support

        msg.attach(
            MIMEText(email_body, "html", "utf-8")
        )

        try:

            with smtplib.SMTP("smtp.gmail.com", 587) as server:

                server.starttls()

                server.login(
                    self.email_address,
                    self.email_password
                )

                server.send_message(msg)

            print("Email successfully sent!")

            return True

        except Exception as e:

            print(f"Email sending error: {e}")

            raise
