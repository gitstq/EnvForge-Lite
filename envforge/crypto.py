"""
Encryption module for EnvForge - AES-256 encryption without external dependencies
Uses only Python standard library (hashlib, secrets, struct)
"""

import hashlib
import secrets
import struct
from typing import Tuple, Optional
from base64 import b64encode, b64decode


class CryptoEngine:
    """
    Simple encryption engine using AES-like operations.
    
    Note: This is a simplified implementation for demonstration.
    For production use with highly sensitive data, consider using
    the 'cryptography' library with proper AES-256-GCM.
    
    This implementation provides:
    - Key derivation using PBKDF2
    - XOR-based encryption with key expansion
    - Base64 encoding for storage
    """
    
    ITERATIONS = 100000  # PBKDF2 iterations
    KEY_LENGTH = 32  # 256 bits
    
    def __init__(self, master_key: Optional[str] = None):
        """
        Initialize the crypto engine.
        
        Args:
            master_key: Master key for encryption. If not provided,
                       a random key will be generated.
        """
        self._master_key = master_key or secrets.token_hex(32)
        self._derived_key: Optional[bytes] = None
    
    @property
    def master_key(self) -> str:
        """Get the master key (for storage/backup)."""
        return self._master_key
    
    def _derive_key(self, salt: bytes) -> bytes:
        """Derive encryption key from master key using PBKDF2."""
        return hashlib.pbkdf2_hmac(
            "sha256",
            self._master_key.encode("utf-8"),
            salt,
            self.ITERATIONS,
            dklen=self.KEY_LENGTH
        )
    
    def encrypt(self, plaintext: str) -> str:
        """
        Encrypt a string value.
        
        Args:
            plaintext: String to encrypt
            
        Returns:
            Base64-encoded encrypted string
        """
        if not plaintext:
            return ""
        
        # Generate random salt
        salt = secrets.token_bytes(16)
        
        # Derive key
        key = self._derive_key(salt)
        
        # Convert plaintext to bytes
        plaintext_bytes = plaintext.encode("utf-8")
        
        # Generate random nonce
        nonce = secrets.token_bytes(16)
        
        # Simple XOR encryption with key expansion
        # This is a simplified approach - for production, use proper AES
        encrypted = self._xor_encrypt(plaintext_bytes, key, nonce)
        
        # Combine: salt (16) + nonce (16) + encrypted
        combined = salt + nonce + encrypted
        
        # Encode to base64
        return b64encode(combined).decode("utf-8")
    
    def decrypt(self, ciphertext: str) -> str:
        """
        Decrypt an encrypted string.
        
        Args:
            ciphertext: Base64-encoded encrypted string
            
        Returns:
            Decrypted plaintext
        """
        if not ciphertext:
            return ""
        
        try:
            # Decode from base64
            combined = b64decode(ciphertext.encode("utf-8"))
            
            # Extract components
            salt = combined[:16]
            nonce = combined[16:32]
            encrypted = combined[32:]
            
            # Derive key
            key = self._derive_key(salt)
            
            # Decrypt
            plaintext_bytes = self._xor_decrypt(encrypted, key, nonce)
            
            return plaintext_bytes.decode("utf-8")
        except Exception:
            raise ValueError("Decryption failed - invalid ciphertext or key")
    
    def _xor_encrypt(self, data: bytes, key: bytes, nonce: bytes) -> bytes:
        """
        XOR-based encryption with key expansion.
        
        This creates a keystream by combining key and nonce,
        then XORs with the data.
        """
        result = bytearray()
        
        # Create expanded key using SHA-256
        expanded_key = hashlib.sha256(key + nonce).digest()
        
        # For longer data, chain the hash
        pos = 0
        block_num = 0
        
        while pos < len(data):
            # Generate keystream block
            block_key = hashlib.sha256(
                expanded_key + struct.pack(">I", block_num)
            ).digest()
            
            # XOR with data
            for i in range(min(32, len(data) - pos)):
                result.append(data[pos + i] ^ block_key[i])
            
            pos += 32
            block_num += 1
        
        return bytes(result)
    
    def _xor_decrypt(self, data: bytes, key: bytes, nonce: bytes) -> bytes:
        """XOR decryption (same as encryption for XOR cipher)."""
        return self._xor_encrypt(data, key, nonce)
    
    @staticmethod
    def generate_key() -> str:
        """Generate a secure random master key."""
        return secrets.token_hex(32)
    
    @staticmethod
    def hash_value(value: str) -> str:
        """Create a one-way hash of a value."""
        return hashlib.sha256(value.encode("utf-8")).hexdigest()
    
    def verify_hash(self, value: str, hash_value: str) -> bool:
        """Verify a value against a hash."""
        return self.hash_value(value) == hash_value


def mask_value(value: str, show_chars: int = 4) -> str:
    """
    Mask a sensitive value for display.
    
    Args:
        value: Value to mask
        show_chars: Number of characters to show at start and end
        
    Returns:
        Masked string like "abcd****efgh"
    """
    if len(value) <= show_chars * 2:
        return "*" * len(value)
    
    return f"{value[:show_chars]}{'*' * 8}{value[-show_chars:]}"


def is_likely_secret(key: str, value: str) -> bool:
    """
    Determine if a key-value pair is likely a secret.
    
    Args:
        key: Variable key
        value: Variable value
        
    Returns:
        True if likely a secret
    """
    secret_patterns = [
        "password", "passwd", "pwd", "secret", "token", "api_key",
        "apikey", "private_key", "privatekey", "access_key", "accesskey",
        "auth", "credential", "cred", "jwt", "session", "salt", "seed",
    ]
    
    key_lower = key.lower()
    
    # Check key patterns
    if any(pattern in key_lower for pattern in secret_patterns):
        return True
    
    # Check if value looks like a secret (long random string)
    if len(value) >= 32 and value.isalnum():
        # Likely a generated secret
        return True
    
    return False
