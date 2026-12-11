"""Проверка ролей пользователя."""

from src.models.user import Role
from src.utils.exceptions import PermissionDenied


def require_role(user, *roles) -> None:
    """Разрешить действие только указанным ролям."""
    if user is None:
        raise PermissionDenied("Требуется авторизация")
    if user.role not in roles:
        raise PermissionDenied("Недостаточно прав для выполнения действия")


def require_admin(user) -> None:
    require_role(user, Role.ADMINISTRATOR)


def require_staff(user) -> None:
    require_role(user, Role.SPECIALIST, Role.ADMINISTRATOR)
