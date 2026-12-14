"""Модель пользователя и роли."""

from dataclasses import dataclass
from enum import Enum


class Role(str, Enum):
    CLIENT = "client"
    SPECIALIST = "specialist"
    ADMINISTRATOR = "administrator"


ROLE_LABELS = {
    Role.CLIENT: "Клиент",
    Role.SPECIALIST: "Специалист поддержки",
    Role.ADMINISTRATOR: "Администратор",
}


@dataclass
class User:
    id: int
    login: str
    name: str
    email: str
    role: Role
    is_active: bool
    created_at: str

    @classmethod
    def from_row(cls, row) -> "User":
        return cls(
            id=row["id"],
            login=row["login"],
            name=row["name"],
            email=row["email"],
            role=Role(row["role"]),
            is_active=bool(row["is_active"]),
            created_at=row["created_at"],
        )

    @property
    def role_label(self) -> str:
        return ROLE_LABELS[self.role]

    @property
    def is_admin(self) -> bool:
        return self.role == Role.ADMINISTRATOR

    @property
    def is_staff(self) -> bool:
        return self.role in (Role.SPECIALIST, Role.ADMINISTRATOR)
