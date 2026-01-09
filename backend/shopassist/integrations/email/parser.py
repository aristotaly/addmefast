from __future__ import annotations

from email.message import Message

from bs4 import BeautifulSoup


def extract_text(msg: Message) -> str:
    """
    Extract a best-effort plain text body from an email message.
    Prefers text/plain; falls back to text/html.
    """
    text_parts: list[str] = []
    html_parts: list[str] = []

    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            disp = (part.get("Content-Disposition") or "").lower()
            if "attachment" in disp:
                continue
            payload = part.get_payload(decode=True)
            if payload is None:
                continue
            charset = part.get_content_charset() or "utf-8"
            try:
                body = payload.decode(charset, errors="replace")
            except LookupError:
                body = payload.decode("utf-8", errors="replace")
            if ctype == "text/plain":
                text_parts.append(body)
            elif ctype == "text/html":
                html_parts.append(body)
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            charset = msg.get_content_charset() or "utf-8"
            body = payload.decode(charset, errors="replace")
            if msg.get_content_type() == "text/html":
                html_parts.append(body)
            else:
                text_parts.append(body)

    if text_parts:
        return "\n".join(text_parts).strip()
    if html_parts:
        soup = BeautifulSoup("\n".join(html_parts), "lxml")
        return soup.get_text("\n").strip()
    return ""

