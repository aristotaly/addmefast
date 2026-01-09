"""Encryption utilities for storing secrets at rest."""

import base64
import os

from cryptography.fernet import Fernet, InvalidToken

from shopassist.core.config import settings


def get_fernet() -> Fernet:
    """Get Fernet instance with the configured encryption key."""
    key = settings.encryption_key
    if not key:
        # In development, generate a key if not provided
        if settings.app_env == "development":
            key = base64.urlsafe_b64encode(os.urandom(32)).decode()
        else:
            raise ValueError("ENCRYPTION_KEY must be set in production")
    return Fernet(key.encode() if isinstance(key, str) else key)


def encrypt_value(value: str) -> str:
    """Encrypt a string value."""
    fernet = get_fernet()
    return fernet.encrypt(value.encode()).decode()


def decrypt_value(encrypted_value: str) -> str:
    """Decrypt an encrypted string value."""
    fernet = get_fernet()
    try:
        return fernet.decrypt(encrypted_value.encode()).decode()
    except InvalidToken:
        raise ValueError("Failed to decrypt value - invalid token or key")


def generate_encryption_key() -> str:
    """Generate a new Fernet encryption key."""
    return base64.urlsafe_b64encode(os.urandom(32)).decode()
