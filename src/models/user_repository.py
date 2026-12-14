"""Репозиторий пользователей."""

import sqlite3
from datetime import datetime

from src.models.user import Role, User
from src.utils.exceptions import ConflictError


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class UserRepository:
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection

    def get(self, user_id: int) -> User | None:
        row = self.connection.execute(
            "SELECT * FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        return User.from_row(row) if row else None

    def get_by_login(self, login: str) -> User | None:
        row = self.connection.execute(
            "SELECT * FROM users WHERE lower(login) = lower(?)", (login,)
        ).fetchone()
        return User.from_row(row) if row else None

    def get_password_hash(self, user_id: int) -> str | None:
        row = self.connection.execute(
            "SELECT password_hash FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        return row["password_hash"] if row else None

    def list_all(self) -> list[User]:
        rows = self.connection.execute(
            "SELECT * FROM users ORDER BY created_at, id"
        ).fetchall()
        return [User.from_row(row) for row in rows]

    def list_staff(self) -> list[User]:
        rows = self.connection.execute(
            "SELECT * FROM users WHERE role IN (?, ?) AND is_active = 1 "
            "ORDER BY name",
            (Role.SPECIALIST.value, Role.ADMINISTRATOR.value),
        ).fetchall()
        return [User.from_row(row) for row in rows]

    def create(self, login: str, name: str, email: str, password_hash: str,
               role: Role) -> User:
        try:
            cursor = self.connection.execute(
                "INSERT INTO users (login, name, email, password_hash, role, "
                "is_active, created_at) VALUES (?, ?, ?, ?, ?, 1, ?)",
                (login, name, email, password_hash, role.value, _now()),
            )
        except sqlite3.IntegrityError:
            raise ConflictError("Логин уже занят") from None
        self.connection.commit()
        return self.get(cursor.lastrowid)

    def update_profile(self, user_id: int, name: str, email: str) -> User:
        self.connection.execute(
            "UPDATE users SET name = ?, email = ? WHERE id = ?",
            (name, email, user_id),
        )
        self.connection.commit()
        return self.get(user_id)

    def set_role(self, user_id: int, role: Role) -> User:
        self.connection.execute(
            "UPDATE users SET role = ? WHERE id = ?", (role.value, user_id)
        )
        self.connection.commit()
        return self.get(user_id)

    def set_active(self, user_id: int, active: bool) -> User:
        self.connection.execute(
            "UPDATE users SET is_active = ? WHERE id = ?", (1 if active else 0, user_id)
        )
        self.connection.commit()
        return self.get(user_id)

    def count_admins(self, active_only: bool = True) -> int:
        query = "SELECT COUNT(*) AS total FROM users WHERE role = ?"
        params = [Role.ADMINISTRATOR.value]
        if active_only:
            query += " AND is_active = 1"
        return self.connection.execute(query, params).fetchone()["total"]
