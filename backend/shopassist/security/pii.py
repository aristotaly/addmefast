from __future__ import annotations

import hashlib

from shopassist.core.settings import settings


def hash_email(email: str) -> str:
    normalized = email.strip().lower().encode()
    key = settings.pii_hash_key.encode()
    return hashlib.sha256(key + b":" + normalized).hexdigest()

