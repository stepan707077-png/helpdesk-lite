"""Модели заявки, комментария и записи истории."""

from dataclasses import dataclass
from enum import Enum


class TicketStatus(str, Enum):
    NEW = "NEW"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


class TicketPriority(str, Enum):
    LOW = "LOW"
    NORMAL = "NORMAL"
    HIGH = "HIGH"


STATUS_LABELS = {
    TicketStatus.NEW: "Новая",
    TicketStatus.IN_PROGRESS: "В работе",
    TicketStatus.RESOLVED: "Решена",
    TicketStatus.CLOSED: "Закрыта",
}

PRIORITY_LABELS = {
    TicketPriority.LOW: "Низкий",
    TicketPriority.NORMAL: "Обычный",
    TicketPriority.HIGH: "Высокий",
}

CATEGORIES = ("Почта", "Оборудование", "Программное обеспечение", "Доступ", "Другое")


@dataclass
class Ticket:
    id: int
    subject: str
    description: str
    category: str
    priority: TicketPriority
    status: TicketStatus
    author_id: int
    assignee_id: int | None
    created_at: str
    updated_at: str

    @classmethod
    def from_row(cls, row) -> "Ticket":
        return cls(
            id=row["id"],
            subject=row["subject"],
            description=row["description"],
            category=row["category"],
            priority=TicketPriority(row["priority"]),
            status=TicketStatus(row["status"]),
            author_id=row["author_id"],
            assignee_id=row["assignee_id"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    @property
    def status_label(self) -> str:
        return STATUS_LABELS[self.status]

    @property
    def priority_label(self) -> str:
        return PRIORITY_LABELS[self.priority]


@dataclass
class Comment:
    id: int
    ticket_id: int
    author_id: int
    text: str
    is_internal: bool
    created_at: str

    @classmethod
    def from_row(cls, row) -> "Comment":
        return cls(
            id=row["id"],
            ticket_id=row["ticket_id"],
            author_id=row["author_id"],
            text=row["text"],
            is_internal=bool(row["is_internal"]),
            created_at=row["created_at"],
        )


@dataclass
class HistoryEntry:
    id: int
    ticket_id: int
    actor_id: int
    action: str
    old_value: str | None
    new_value: str | None
    created_at: str

    @classmethod
    def from_row(cls, row) -> "HistoryEntry":
        return cls(
            id=row["id"],
            ticket_id=row["ticket_id"],
            actor_id=row["actor_id"],
            action=row["action"],
            old_value=row["old_value"],
            new_value=row["new_value"],
            created_at=row["created_at"],
        )
