"""Проверка пользовательского ввода."""

import re

from src.utils.exceptions import ValidationError

LOGIN_RE = re.compile(r"^[A-Za-z0-9_]{3,32}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
MAX_ID = 2**63 - 1


def require_text(value, field: str, min_len: int = 1, max_len: int = 255) -> str:
    """Проверить строку и вернуть её без крайних пробелов."""
    text = (value or "").strip()
    if len(text) < min_len:
        raise ValidationError(f"Поле «{field}» не может быть пустым", field=field)
    if len(text) > max_len:
        raise ValidationError(
            f"Поле «{field}» не должно превышать {max_len} символов", field=field
        )
    return text


def validate_login(value) -> str:
    login = require_text(value, "Логин", 3, 32)
    if not LOGIN_RE.match(login):
        raise ValidationError(
            "Логин должен содержать 3–32 латинские буквы, цифры или знак подчёркивания",
            field="login",
        )
    return login


def validate_password(value) -> str:
    password = value or ""
    if len(password) < 8:
        raise ValidationError("Пароль должен содержать не менее 8 символов", field="password")
    if len(password) > 128:
        raise ValidationError("Пароль не должен превышать 128 символов", field="password")
    if not re.search(r"[A-Za-zА-Яа-я]", password) or not re.search(r"\d", password):
        raise ValidationError(
            "Пароль должен содержать хотя бы одну букву и одну цифру", field="password"
        )
    return password


def validate_email(value) -> str:
    email = require_text(value, "E-mail", 5, 120)
    if not EMAIL_RE.match(email):
        raise ValidationError("Укажите корректный адрес e-mail", field="email")
    return email


def validate_name(value) -> str:
    return require_text(value, "Имя", 2, 80)


def validate_subject(value) -> str:
    return require_text(value, "Тема", 3, 120)


def validate_description(value) -> str:
    return require_text(value, "Описание", 5, 5000)


def validate_comment(value) -> str:
    return require_text(value, "Комментарий", 1, 2000)


def parse_id(value) -> int:
    """Преобразовать идентификатор, не допуская OverflowError."""
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ValidationError("Некорректный идентификатор") from None
    if number < 1 or number > MAX_ID:
        raise ValidationError("Некорректный идентификатор")
    return number
