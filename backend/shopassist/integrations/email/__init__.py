"""Email integration module."""

from shopassist.integrations.email.imap_client import IMAPClient
from shopassist.integrations.email.smtp_client import SMTPClient
from shopassist.integrations.email.parser import EmailParser

__all__ = ["IMAPClient", "SMTPClient", "EmailParser"]
