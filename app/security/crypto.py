
#* Message encryption (Fernet) and Argon2 password hashing.
#/ Шифрование сообщений (Fernet) и хеширование паролей Argon2.

import base64
import hashlib
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from cryptography.fernet import Fernet, InvalidToken

from app.config import settings

#! Never lower these cost parameters — they are the whole point of argon2.
#! Не снижай параметры стоимости — в них вся суть argon2.
_hasher = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=4)

#* Fernet cipher used for message text at rest. Built lazily from the key.
#/ Шифр Fernet для текста сообщений в БД. Создаётся лениво из ключа.
_fernet = None


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(hashed: str, password: str) -> bool:
    try:
        return _hasher.verify(hashed, password)
    except (VerifyMismatchError, InvalidHashError, ValueError):
        return False


def new_session_token() -> str:
    return secrets.token_urlsafe(32)


def new_slug(length: int = 6) -> str:
    alphabet = "0123456789abcdefghijklmnopqrstuvwxyz"
    return "".join(secrets.choice(alphabet) for _ in range(length))


#* ---------------------------------------------------------------
#* Message encryption at rest (Fernet / AES-128-CBC + HMAC).
#* The key is a SHA-256 digest of BS_ENCRYPTION_KEY, so any passphrase works.
#/ Шифрование сообщений в БД (Fernet / AES-128-CBC + HMAC).
#/ Ключ — SHA-256 от BS_ENCRYPTION_KEY, подойдёт любая фраза.
#* ---------------------------------------------------------------
def _get_fernet() -> Fernet:
    global _fernet
    if _fernet is None:
        #* Dev fallback only; production MUST set BS_ENCRYPTION_KEY.
        #? Запасной вариант только для разработки; в проде BS_ENCRYPTION_KEY обязателен.
        secret = settings.encryption_key or "dev-only-key-change-me"
        digest = hashlib.sha256(secret.encode("utf-8")).digest()
        _fernet = Fernet(base64.urlsafe_b64encode(digest))
    return _fernet


def encrypt_text(text: str) -> str:
    if not text:
        return text
    return _get_fernet().encrypt(text.encode("utf-8")).decode("utf-8")


def decrypt_text(token: str) -> str:
    if not token:
        return token
    try:
        return _get_fernet().decrypt(token.encode("utf-8")).decode("utf-8")
    except (InvalidToken, ValueError):
        #* Legacy plaintext rows survive instead of turning into garbage.
        #/ Старые строки без шифрования показываются как есть, а не мусором.
        return token
