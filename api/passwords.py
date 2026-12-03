"""Argon2id через pwdlib (SEC-02) и DUMMY_HASH для выравнивания времени входа (SEC-03)."""
from pwdlib import PasswordHash

_hasher = PasswordHash.recommended()  # Argon2id


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password, password_hash)
    except Exception:  # битый хеш = отказ, а не 500
        return False


# Проверяется, когда пользователя с таким e-mail нет: время ответа не выдаёт, что адрес не найден.
DUMMY_HASH = _hasher.hash("dummy-password-that-matches-nothing")
