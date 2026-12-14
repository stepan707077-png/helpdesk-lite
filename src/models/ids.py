"""Безопасное преобразование идентификаторов."""

from src.utils.exceptions import ValidationError
from src.utils.validators import parse_id


def is_valid_id(value) -> bool:
    """Проверить, что значение является допустимым идентификатором."""
    try:
        parse_id(value)
    except ValidationError:
        return False
    return True
