"""Email parsing utilities."""

import re
from dataclasses import dataclass
from email.message import Message
from email.utils import parseaddr, parsedate_to_datetime
from typing import Any

from bs4 import BeautifulSoup
import html2text


@dataclass
class ParsedEmail:
    """Parsed email data."""

    message_id: str
    from_email: str
    from_name: str | None
    to_email: str
    subject: str
    body_text: str
    body_html: str | None
    date: str | None
    in_reply_to: str | None
    references: list[str]


class EmailParser:
    """Parser for incoming emails."""

    # Patterns to strip from email body
    SIGNATURE_PATTERNS = [
        r"--\s*\n",  # Standard signature delimiter
        r"Sent from my iPhone",
        r"Sent from my Android",
        r"Get Outlook for",
    ]

    QUOTE_PATTERNS = [
        r"On .+ wrote:",
        r"From:.+\nSent:.+\nTo:.+\nSubject:",
        r"-----Original Message-----",
        r"________________________________",
    ]

    def __init__(self):
        """Initialize the email parser."""
        self.html_converter = html2text.HTML2Text()
        self.html_converter.ignore_links = False
        self.html_converter.ignore_images = True
        self.html_converter.body_width = 0

    def parse(self, message: Message) -> ParsedEmail:
        """
        Parse an email message.

        Args:
            message: Email message object

        Returns:
            ParsedEmail with extracted data
        """
        # Extract headers
        message_id = message.get("Message-ID", "")
        from_header = message.get("From", "")
        to_header = message.get("To", "")
        subject = message.get("Subject", "(No Subject)")
        date = message.get("Date")
        in_reply_to = message.get("In-Reply-To")
        references = message.get("References", "").split()

        # Parse from address
        from_name, from_email = parseaddr(from_header)
        _, to_email = parseaddr(to_header)

        # Extract body
        body_text, body_html = self._extract_body(message)

        # Clean the text body
        body_text = self._clean_body(body_text)

        return ParsedEmail(
            message_id=message_id,
            from_email=from_email,
            from_name=from_name or None,
            to_email=to_email,
            subject=subject,
            body_text=body_text,
            body_html=body_html,
            date=date,
            in_reply_to=in_reply_to,
            references=references,
        )

    def _extract_body(self, message: Message) -> tuple[str, str | None]:
        """Extract text and HTML body from message."""
        body_text = ""
        body_html = None

        if message.is_multipart():
            for part in message.walk():
                content_type = part.get_content_type()
                content_disposition = str(part.get("Content-Disposition", ""))

                # Skip attachments
                if "attachment" in content_disposition:
                    continue

                if content_type == "text/plain":
                    payload = part.get_payload(decode=True)
                    if payload:
                        charset = part.get_content_charset() or "utf-8"
                        body_text = payload.decode(charset, errors="replace")

                elif content_type == "text/html":
                    payload = part.get_payload(decode=True)
                    if payload:
                        charset = part.get_content_charset() or "utf-8"
                        body_html = payload.decode(charset, errors="replace")
        else:
            content_type = message.get_content_type()
            payload = message.get_payload(decode=True)

            if payload:
                charset = message.get_content_charset() or "utf-8"
                text = payload.decode(charset, errors="replace")

                if content_type == "text/html":
                    body_html = text
                else:
                    body_text = text

        # If we only have HTML, convert to text
        if not body_text and body_html:
            body_text = self._html_to_text(body_html)

        return body_text, body_html

    def _html_to_text(self, html: str) -> str:
        """Convert HTML to plain text."""
        # Use html2text for conversion
        text = self.html_converter.handle(html)
        return text.strip()

    def _clean_body(self, body: str) -> str:
        """Clean email body by removing signatures and quoted replies."""
        lines = body.split("\n")
        clean_lines = []
        stop_processing = False

        for line in lines:
            # Check for signature/quote patterns
            for pattern in self.SIGNATURE_PATTERNS + self.QUOTE_PATTERNS:
                if re.search(pattern, line, re.IGNORECASE):
                    stop_processing = True
                    break

            if stop_processing:
                break

            clean_lines.append(line)

        result = "\n".join(clean_lines).strip()

        # Remove excessive whitespace
        result = re.sub(r"\n{3,}", "\n\n", result)

        return result

    def extract_order_number(self, text: str) -> str | None:
        """Extract order number from email text."""
        # Common patterns for order numbers
        patterns = [
            r"order\s*#?\s*(\d{4,})",
            r"order\s+number[:\s]+#?(\d{4,})",
            r"#(\d{4,})",
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)

        return None
