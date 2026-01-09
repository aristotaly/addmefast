"""Tests for encryption module."""

import pytest
from unittest.mock import patch

from shopassist.core.encryption import (
    decrypt_value,
    encrypt_value,
    generate_encryption_key,
)


class TestEncryption:
    """Tests for encryption functions."""

    def test_generate_encryption_key(self):
        """Test generating encryption key."""
        key = generate_encryption_key()
        
        assert key is not None
        assert len(key) == 44  # Base64 encoded 32 bytes

    def test_encrypt_decrypt_roundtrip(self):
        """Test encrypting and decrypting a value."""
        key = generate_encryption_key()
        
        with patch("shopassist.core.encryption.settings") as mock_settings:
            mock_settings.encryption_key = key
            mock_settings.app_env = "development"
            
            original = "my secret value"
            encrypted = encrypt_value(original)
            decrypted = decrypt_value(encrypted)
            
            assert encrypted != original
            assert decrypted == original

    def test_different_encryptions_different_output(self):
        """Test that encrypting the same value twice produces different outputs."""
        key = generate_encryption_key()
        
        with patch("shopassist.core.encryption.settings") as mock_settings:
            mock_settings.encryption_key = key
            mock_settings.app_env = "development"
            
            value = "my secret"
            encrypted1 = encrypt_value(value)
            encrypted2 = encrypt_value(value)
            
            # Fernet uses a random IV, so encryptions should differ
            assert encrypted1 != encrypted2
            
            # But both should decrypt to the same value
            assert decrypt_value(encrypted1) == value
            assert decrypt_value(encrypted2) == value

    def test_decrypt_with_wrong_key_fails(self):
        """Test that decryption with wrong key fails."""
        key1 = generate_encryption_key()
        key2 = generate_encryption_key()
        
        with patch("shopassist.core.encryption.settings") as mock_settings:
            mock_settings.encryption_key = key1
            mock_settings.app_env = "development"
            
            encrypted = encrypt_value("secret")
        
        with patch("shopassist.core.encryption.settings") as mock_settings:
            mock_settings.encryption_key = key2
            mock_settings.app_env = "development"
            
            with pytest.raises(ValueError, match="Failed to decrypt"):
                decrypt_value(encrypted)
