import re
import string

import bcrypt

MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 64


def hash_password(password: str) -> str:
    if password is None:
        return None
    # Кодируем пароль в bytes и хешируем
    password_bytes = password.encode("utf-8")
    hashed = bcrypt.hashpw(password_bytes, bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    if plain_password is None or hashed_password is None:
        return False
    try:
        plain_bytes = plain_password.encode("utf-8")
        hashed_bytes = hashed_password.encode("utf-8")
        return bcrypt.checkpw(plain_bytes, hashed_bytes)
    except Exception:
        return False


def validate_password(password: str) -> str:
    """
    :raise
        ValueError
    """
    if not isinstance(password, str):
        raise ValueError("Пароль должен быть строкой")

    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError("Пароль должен содержать минимум 8 символов")

    if len(password) > MAX_PASSWORD_LENGTH:
        raise ValueError("Пароль должен содержать не более 64 символов")

    if not re.fullmatch(r"[A-Za-z0-9_~.\-!@#$%^&*()]+", password):
        raise ValueError(
            "Пароль может содержать только латинские буквы, цифры и символы пунктуации"
        )

    if not re.search(r"\d", password):
        raise ValueError("Пароль должен содержать хотя бы одну цифру")

    if not re.search(r"[A-Za-z]", password):
        raise ValueError("Пароль должен содержать хотя бы одну латинскую букву")

    return password
