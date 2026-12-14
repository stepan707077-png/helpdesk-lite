"""Регистрация и аутентификация."""

from src.models.user import Role, User
from src.models.user_repository import UserRepository
from src.utils.exceptions import AuthenticationError, ConflictError, NotFoundError
from src.utils.security import hash_password, verify_password
from src.utils.validators import (
    validate_email,
    validate_login,
    validate_name,
    validate_password,
)


class AuthService:
    def __init__(self, users: UserRepository):
        self.users = users

    def register(self, login, name, email, password) -> User:
        login = validate_login(login)
        name = validate_name(name)
        email = validate_email(email)
        password = validate_password(password)
        if self.users.get_by_login(login):
            raise ConflictError("Логин уже занят", field="login")
        return self.users.create(login, name, email, hash_password(password), Role.CLIENT)

    def authenticate(self, login, password) -> User:
        user = self.users.get_by_login((login or "").strip())
        if user is None or not user.is_active:
            raise AuthenticationError("Неверный логин или пароль")
        stored = self.users.get_password_hash(user.id)
        if not stored or not verify_password(password or "", stored):
            raise AuthenticationError("Неверный логин или пароль")
        return user

    def bootstrap_admin(self, login, name, email, password) -> User:
        login = validate_login(login)
        name = validate_name(name)
        email = validate_email(email)
        password = validate_password(password)
        if self.users.get_by_login(login):
            raise ConflictError("Логин уже занят", field="login")
        return self.users.create(
            login, name, email, hash_password(password), Role.ADMINISTRATOR
        )

    def get_user(self, user_id) -> User:
        user = self.users.get(user_id)
        if user is None:
            raise NotFoundError("Пользователь не найден")
        return user
