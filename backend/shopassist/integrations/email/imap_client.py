"""IMAP email client for polling inbound emails."""

import asyncio
import email
from email.message import Message
from typing import AsyncGenerator

from shopassist.core.encryption import decrypt_value
from shopassist.core.exceptions import EmailError


class IMAPClient:
    """
    Async IMAP client for email polling.

    Uses aioimaplib for async IMAP operations.
    """

    def __init__(
        self,
        host: str,
        port: int,
        username: str,
        password: str,
        folder: str = "INBOX",
        use_ssl: bool = True,
        encrypted: bool = True,
    ):
        """
        Initialize IMAP client.

        Args:
            host: IMAP server hostname
            port: IMAP server port
            username: Login username
            password: Login password
            folder: Mailbox folder to poll
            use_ssl: Use SSL connection
            encrypted: Whether password is encrypted
        """
        self.host = host
        self.port = port
        self.username = username
        self.password = decrypt_value(password) if encrypted else password
        self.folder = folder
        self.use_ssl = use_ssl
        self._client = None

    async def connect(self) -> None:
        """Connect to the IMAP server."""
        try:
            from aioimaplib import IMAP4_SSL, IMAP4

            if self.use_ssl:
                self._client = IMAP4_SSL(host=self.host, port=self.port)
            else:
                self._client = IMAP4(host=self.host, port=self.port)

            await self._client.wait_hello_from_server()
            await self._client.login(self.username, self.password)
            await self._client.select(self.folder)

        except Exception as e:
            raise EmailError(f"Failed to connect to IMAP server: {e}")

    async def disconnect(self) -> None:
        """Disconnect from the IMAP server."""
        if self._client:
            try:
                await self._client.logout()
            except Exception:
                pass
            self._client = None

    async def fetch_new_messages(
        self,
        since_uid: int | None = None,
    ) -> AsyncGenerator[tuple[int, Message], None]:
        """
        Fetch new messages since the given UID.

        Args:
            since_uid: Last seen UID (fetch messages after this)

        Yields:
            Tuples of (uid, message)
        """
        if not self._client:
            raise EmailError("Not connected to IMAP server")

        try:
            # Build search criteria
            if since_uid:
                criteria = f"UID {since_uid + 1}:*"
            else:
                criteria = "UNSEEN"

            # Search for messages
            result, data = await self._client.uid("search", None, criteria)

            if result != "OK":
                return

            uids = data[0].split()
            if not uids:
                return

            for uid in uids:
                uid_int = int(uid)

                # Skip the since_uid itself (search is inclusive)
                if since_uid and uid_int <= since_uid:
                    continue

                # Fetch the message
                result, data = await self._client.uid("fetch", uid, "(RFC822)")

                if result != "OK":
                    continue

                # Parse the email
                raw_email = data[1]
                if isinstance(raw_email, tuple):
                    raw_email = raw_email[1]

                message = email.message_from_bytes(raw_email)
                yield uid_int, message

        except Exception as e:
            raise EmailError(f"Failed to fetch messages: {e}")

    async def mark_as_read(self, uid: int) -> None:
        """Mark a message as read."""
        if not self._client:
            raise EmailError("Not connected to IMAP server")

        try:
            await self._client.uid("store", str(uid), "+FLAGS", r"(\Seen)")
        except Exception as e:
            raise EmailError(f"Failed to mark message as read: {e}")

    async def get_latest_uid(self) -> int | None:
        """Get the UID of the latest message."""
        if not self._client:
            raise EmailError("Not connected to IMAP server")

        try:
            result, data = await self._client.uid("search", None, "ALL")

            if result != "OK" or not data[0]:
                return None

            uids = data[0].split()
            if uids:
                return int(uids[-1])

            return None

        except Exception as e:
            raise EmailError(f"Failed to get latest UID: {e}")
