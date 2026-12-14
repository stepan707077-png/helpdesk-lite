"""Управление пользователями (только администратор)."""

from src.models.user import Role, User
from src.models.user_repository import UserRepository
from src.utils.exceptions import ConflictError, NotFoundError, ValidationError
from src.utils.permissions import require_admin
from src.utils.security import hash_password
from src.utils.validators import (
    parse_id,
    validate_email,
    validate_login,
    validate_name,
    validate_password,
)


class UserService:
    def __init__(self, users: UserRepository):
        self.users = users

    def list_users(self, actor: User) -> list[User]:
        require_admin(actor)
        return self.users.list_all()

    def list_staff(self, actor: User) -> list[User]:
        require_admin(actor)
        return self.users.list_staff()

    def get(self, actor: User, user_id: int) -> User:
        require_admin(actor)
        user = self.users.get(user_id)
        if user is None:
            raise NotFoundError("Пользователь не найден")
        return user

    def create_user(self, actor: User, login, name, email, password, role) -> User:
        require_admin(actor)
        login = validate_login(login)
        name = validate_name(name)
        email = validate_email(email)
        password = validate_password(password)
        try:
            parsed_role = Role(role)
        except (TypeError, ValueError):
            raise ValidationError("Некорректная роль") from None
        if self.users.get_by_login(login):
            raise ConflictError("Логин уже занят", field="login")
        return self.users.create(login, name, email, hash_password(password), parsed_role)

    def update_profile(self, actor: User, user_id: int, name, email) -> User:
        require_admin(actor)
        target = self._target(user_id)
        return self.users.update_profile(
            target.id, validate_name(name), validate_email(email)
        )

    def change_role(self, actor: User, user_id: int, role) -> User:
        require_admin(actor)
        target = self._target(user_id)
        try:
            parsed_role = Role(role)
        except (TypeError, ValueError):
            raise ValidationError("Некорректная роль") from None
        if (target.role == Role.ADMINISTRATOR and parsed_role != Role.ADMINISTRATOR
                and self.users.count_admins() <= 1):
            raise ConflictError("Нельзя лишить прав последнего администратора")
        return self.users.set_role(target.id, parsed_role)

    def set_active(self, actor: User, user_id: int, active: bool) -> User:
        require_admin(actor)
        target = self._target(user_id)
        if target.id == actor.id and not active:
            raise ConflictError("Нельзя заблокировать собственную учётную запись")
        if (target.role == Role.ADMINISTRATOR and not active
                and self.users.count_admins() <= 1):
            raise ConflictError("Нельзя заблокировать последнего администратора")
        return self.users.set_active(target.id, active)

    def _target(self, user_id: int) -> User:
        try:
            user_id = parse_id(user_id)
        except ValidationError:
            raise NotFoundError("Пользователь не найден") from None
        target = self.users.get(user_id)
        if target is None:
            raise NotFoundError("Пользователь не найден")
        return target
