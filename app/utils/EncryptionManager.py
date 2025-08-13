# third party modules
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.backends import default_backend
from cryptography.fernet import Fernet, InvalidToken
import os
from typing import Optional, Dict, Any
import json
import base64


class EncryptionManager:
    def __init__(self, password: str, salt: Optional[bytes] = None, iterations: int = 390_000):
        self.iterations = iterations
        self.salt = salt or os.urandom(16)
        self._key = self._derive_key(password, self.salt, iterations)
        self.fernet = Fernet(self._key)

    @staticmethod
    def _derive_key(password: str, salt: bytes, iterations: int) -> bytes:
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=iterations,
            backend=default_backend(),
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode("utf-8")))
        return key

    def encrypt_obj(self, obj: Dict[str, Any]) -> str:
        data = json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        token = self.fernet.encrypt(data)
        return token.decode("utf-8")

    def decrypt_obj(self, token_str: str) -> Dict[str, Any]:
        try:
            data = self.fernet.decrypt(token_str.encode("utf-8"))
            return json.loads(data.decode("utf-8"))
        except InvalidToken:
            raise ValueError("Invalid password or corrupt data")
