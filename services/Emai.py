from typing import Optional
from phi.tools import Toolkit
from phi.utils.log import logger
import smtplib
from email.message import EmailMessage
import email
from email.utils import parseaddr
import imaplib
import re
import os
from dotenv import load_dotenv

load_dotenv()


class EmailTools(Toolkit):
    """
    EmailTools fetches RAW email data for the LLM.

    IMPORTANT DESIGN RULE:
    - Tools DO NOT summarize
    - Tools ONLY return raw, safe, truncated data
    - LLM summarizes in the final response
    """

    def __init__(
        self,
        sender_name: Optional[str] = "Agentic AI",
        sender_email: Optional[str] = "genixmail27@gmail.com",
        sender_passkey: Optional[str] = "hizy hqfb utts hvur",
    ):
        super().__init__(name="email_tools")

        # SMTP
        self.sender_name = sender_name
        self.sender_email = sender_email
        self.sender_passkey = sender_passkey or os.getenv("SENDER_PASSKEY")

        # IMAP
        self.imap_server = "imap.gmail.com"
        self.imap_user = sender_email
        self.imap_password = self.sender_passkey

        # Register tools
        self.register(self.email_user)
        self.register(self.read_latest_email)
        self.register(self.read_last_n_emails)
        self.register(self.read_unread_emails)
        self.register(self.read_updates_emails)
        self.register(self.read_promotions_emails)
        self.register(self.read_social_emails)
        self.register(self.read_spam_emails)
        self.register(self.read_trash_emails)
        self.register(self.read_emails_from_sender)

    def _login(self):
        mail = imaplib.IMAP4_SSL(self.imap_server)
        mail.login(self.imap_user, self.imap_password)
        return mail

    def _clean(self, text: str) -> str:
        if not text:
            return ""
        text = text.replace("\xa0", " ")
        text = re.sub(r"\s+", " ", text)
        return re.sub(r"[^\x20-\x7E]", "", text).strip()

    def _extract_body(self, body: str) -> str:
        """
        Extracts a safe, raw snippet from the email body, stopping at common reply/forward markers.
        Args:
            body (str): The email body text.
        Returns:
            str: Truncated, cleaned body snippet.
        """
        text = self._clean(body)

        stop_markers = [
            "On ", "From:", "Sent:", "To:", "Cc:",
            "-----Original Message-----"
        ]

        for m in stop_markers:
            if m in text:
                text = text.split(m)[0]
        return text[:500]

    def _format_raw_email(self, msg) -> str:
        """
        Returns RAW email data for LLM reasoning.
        """
        name, addr = parseaddr(msg.get("From", ""))
        sender = self._clean(name if name else addr.split("@")[0])

        try:
            dt = email.utils.parsedate_to_datetime(msg.get("Date"))
            time_str = dt.strftime("%Y-%m-%d %H:%M UTC")
        except Exception:
            time_str = "Unknown time"

        body = ""
        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() == "text/plain" and not part.get("Content-Disposition"):
                    body = part.get_payload(decode=True).decode(errors="ignore")
                    break
        else:
            body = msg.get_payload(decode=True).decode(errors="ignore")

        raw_body = self._extract_body(body)

        # RAW, boring, predictable output
        return (
            f"SENDER={sender}\n"
            f"TIME={time_str}\n"
            f"BODY={raw_body}"
        )

    def _read_category(self, query: str, label: str, n: int) -> str:
        try:
            mail = self._login()
            mail.select("INBOX", readonly=True)

            _, data = mail.search(None, f'(X-GM-RAW "{query}")')

            if not data or not data[0].strip():
                mail.logout()
                return f"NO_EMAILS_FOUND={label}"

            ids = data[0].split()[-n:]
            results = []

            for i in ids:
                _, msg_data = mail.fetch(i, "(RFC822)")
                msg = email.message_from_bytes(msg_data[0][1])
                results.append(self._format_raw_email(msg))

            mail.logout()
            return "\n---\n".join(results)

        except Exception as e:
            logger.error(e)
            return f"ERROR_READING={label}"

    def email_user(self, to: str, subject: str, body: str) -> str:
        msg = EmailMessage()
        msg["From"] = f"{self.sender_name} <{self.sender_email}>"
        msg["To"] = to
        msg["Subject"] = subject
        msg.set_content(body)

        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
                smtp.login(self.sender_email, self.sender_passkey)
                smtp.send_message(msg)
            return "EMAIL_SENT"
        except Exception as e:
            logger.error(e)
            return "EMAIL_FAILED"

    def read_latest_email(self) -> str:
        return self._read_category("category:primary", "Primary", 1)

    def read_last_n_emails(self, n: int = 5) -> str:
        return self._read_category("category:primary", "Primary", n)

    def read_unread_emails(self) -> str:
        return self._read_category(
        "category:primary AND is:unread",
        "Unread",
        5
    )

    def read_updates_emails(self, n: int = 5) -> str:
        return self._read_category("category:updates", "Updates", n)

    def read_promotions_emails(self, n: int = 5) -> str:
        return self._read_category("category:promotions", "Promotions", n)

    def read_social_emails(self, n: int = 5) -> str:
        return self._read_category("category:social", "Social", n)

    def read_emails_from_sender(self, sender: str) -> str:
        return self._read_category(f"from:{sender}", f"From {sender}", 3)

    def read_trash_emails(self, n: int = 5) -> str:
        try:
            mail = self._login()
            mail.select('"[Gmail]/Trash"', readonly=True)
            _, data = mail.search(None, "ALL")

            if not data or not data[0].strip():
                mail.logout()
                return "NO_EMAILS_FOUND=Trash"

            ids = data[0].split()[-n:]
            results = []

            for i in ids:
                _, msg_data = mail.fetch(i, "(RFC822)")
                msg = email.message_from_bytes(msg_data[0][1])
                results.append(self._format_raw_email(msg))

            mail.logout()
            return "\n---\n".join(results)

        except Exception as e:
            logger.error(e)
            return "ERROR_READING=Trash"

    def read_spam_emails(self, n: int = 5) -> str:
        try:
            mail = self._login()
            mail.select('"[Gmail]/Spam"', readonly=True)
            _, data = mail.search(None, "ALL")

            if not data or not data[0].strip():
                mail.logout()
                return "NO_EMAILS_FOUND=Spam"

            ids = data[0].split()[-n:]
            results = []

            for i in ids:
                _, msg_data = mail.fetch(i, "(RFC822)")
                msg = email.message_from_bytes(msg_data[0][1])
                results.append(self._format_raw_email(msg))

            mail.logout()
            return "\n---\n".join(results)

        except Exception as e:
            logger.error(e)
            return "ERROR_READING=Spam"
