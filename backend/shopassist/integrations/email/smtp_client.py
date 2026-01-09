"""SMTP email client for sending emails."""

from email.message import EmailMessage

from shopassist.core.config import settings
from shopassist.core.encryption import decrypt_value
from shopassist.core.exceptions import EmailError


class SMTPClient:
    """
    Async SMTP client for sending emails.

    Uses aiosmtplib for async SMTP operations.
    """

    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        username: str | None = None,
        password: str | None = None,
        use_tls: bool = True,
        encrypted: bool = True,
    ):
        """
        Initialize SMTP client.

        Args:
            host: SMTP server hostname
            port: SMTP server port
            username: Login username
            password: Login password
            use_tls: Use TLS
            encrypted: Whether password is encrypted
        """
        self.host = host or settings.smtp_host
        self.port = port or settings.smtp_port
        self.username = username or settings.smtp_user
        self.password = password or settings.smtp_password
        self.use_tls = use_tls

        if encrypted and self.password:
            try:
                self.password = decrypt_value(self.password)
            except Exception:
                pass  # Password might not be encrypted

    async def send_email(
        self,
        to_email: str,
        subject: str,
        body: str,
        from_email: str | None = None,
        from_name: str | None = None,
        reply_to: str | None = None,
        html_body: str | None = None,
    ) -> bool:
        """
        Send an email.

        Args:
            to_email: Recipient email
            subject: Email subject
            body: Plain text body
            from_email: Sender email
            from_name: Sender name
            reply_to: Reply-to address
            html_body: HTML body (optional)

        Returns:
            True if sent successfully
        """
        if not self.host or not self.username:
            raise EmailError("SMTP not configured")

        try:
            import aiosmtplib

            # Build message
            message = EmailMessage()
            message["Subject"] = subject
            message["To"] = to_email

            sender = from_email or self.username
            if from_name:
                message["From"] = f"{from_name} <{sender}>"
            else:
                message["From"] = sender

            if reply_to:
                message["Reply-To"] = reply_to

            # Set body
            message.set_content(body)

            if html_body:
                message.add_alternative(html_body, subtype="html")

            # Send
            await aiosmtplib.send(
                message,
                hostname=self.host,
                port=self.port,
                username=self.username,
                password=self.password,
                start_tls=self.use_tls,
            )

            return True

        except Exception as e:
            raise EmailError(f"Failed to send email: {e}")

    async def send_reply(
        self,
        to_email: str,
        subject: str,
        body: str,
        in_reply_to: str | None = None,
        references: list[str] | None = None,
        from_email: str | None = None,
        from_name: str | None = None,
    ) -> bool:
        """
        Send a reply email with proper threading headers.

        Args:
            to_email: Recipient email
            subject: Email subject
            body: Plain text body
            in_reply_to: Message-ID being replied to
            references: List of Message-IDs in thread
            from_email: Sender email
            from_name: Sender name

        Returns:
            True if sent successfully
        """
        if not self.host or not self.username:
            raise EmailError("SMTP not configured")

        try:
            import aiosmtplib

            message = EmailMessage()
            message["Subject"] = subject
            message["To"] = to_email

            sender = from_email or self.username
            if from_name:
                message["From"] = f"{from_name} <{sender}>"
            else:
                message["From"] = sender

            if in_reply_to:
                message["In-Reply-To"] = in_reply_to

            if references:
                message["References"] = " ".join(references)

            message.set_content(body)

            await aiosmtplib.send(
                message,
                hostname=self.host,
                port=self.port,
                username=self.username,
                password=self.password,
                start_tls=self.use_tls,
            )

            return True

        except Exception as e:
            raise EmailError(f"Failed to send reply: {e}")
