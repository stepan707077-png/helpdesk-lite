"""Репозиторий заявок, комментариев и истории."""

import sqlite3
from datetime import datetime

from src.models.ticket import (
    Comment,
    HistoryEntry,
    Ticket,
    TicketPriority,
    TicketStatus,
)


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _escape_like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class TicketRepository:
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection

    def create(self, subject: str, description: str, category: str,
               priority: TicketPriority, author_id: int) -> Ticket:
        now = _now()
        cursor = self.connection.execute(
            "INSERT INTO tickets (subject, description, category, priority, "
            "status, author_id, assignee_id, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, NULL, ?, ?)",
            (subject, description, category, priority.value,
             TicketStatus.NEW.value, author_id, now, now),
        )
        self.connection.commit()
        return self.get(cursor.lastrowid)

    def get(self, ticket_id: int) -> Ticket | None:
        row = self.connection.execute(
            "SELECT * FROM tickets WHERE id = ?", (ticket_id,)
        ).fetchone()
        return Ticket.from_row(row) if row else None

    def list(self, status: TicketStatus | None = None, search: str | None = None,
             author_id: int | None = None) -> list[Ticket]:
        query = "SELECT * FROM tickets WHERE 1 = 1"
        params: list = []
        if status is not None:
            query += " AND status = ?"
            params.append(status.value)
        if author_id is not None:
            query += " AND author_id = ?"
            params.append(author_id)
        if search:
            pattern = f"%{_escape_like(search.strip())}%"
            query += (" AND (subject LIKE ? ESCAPE '\\' OR "
                      "description LIKE ? ESCAPE '\\')")
            params.extend([pattern, pattern])
        query += " ORDER BY updated_at DESC, id DESC"
        rows = self.connection.execute(query, params).fetchall()
        return [Ticket.from_row(row) for row in rows]

    def update_status(self, ticket_id: int, status: TicketStatus,
                      assignee_id: int | None = None) -> Ticket:
        self.connection.execute(
            "UPDATE tickets SET status = ?, assignee_id = COALESCE(?, assignee_id), "
            "updated_at = ? WHERE id = ?",
            (status.value, assignee_id, _now(), ticket_id),
        )
        self.connection.commit()
        return self.get(ticket_id)

    def assign(self, ticket_id: int, assignee_id: int,
               status: TicketStatus) -> Ticket:
        self.connection.execute(
            "UPDATE tickets SET assignee_id = ?, status = ?, updated_at = ? "
            "WHERE id = ?",
            (assignee_id, status.value, _now(), ticket_id),
        )
        self.connection.commit()
        return self.get(ticket_id)

    def add_comment(self, ticket_id: int, author_id: int, text: str,
                    is_internal: bool) -> Comment:
        now = _now()
        cursor = self.connection.execute(
            "INSERT INTO comments (ticket_id, author_id, text, is_internal, "
            "created_at) VALUES (?, ?, ?, ?, ?)",
            (ticket_id, author_id, text, 1 if is_internal else 0, now),
        )
        self.connection.execute(
            "UPDATE tickets SET updated_at = ? WHERE id = ?", (now, ticket_id)
        )
        self.connection.commit()
        return self.get_comment(cursor.lastrowid)

    def get_comment(self, comment_id: int) -> Comment | None:
        row = self.connection.execute(
            "SELECT * FROM comments WHERE id = ?", (comment_id,)
        ).fetchone()
        return Comment.from_row(row) if row else None

    def list_comments(self, ticket_id: int, include_internal: bool = True) -> list[Comment]:
        query = "SELECT * FROM comments WHERE ticket_id = ?"
        if not include_internal:
            query += " AND is_internal = 0"
        query += " ORDER BY created_at, id"
        rows = self.connection.execute(query, (ticket_id,)).fetchall()
        return [Comment.from_row(row) for row in rows]

    def add_history(self, ticket_id: int, actor_id: int, action: str,
                    old_value: str | None = None,
                    new_value: str | None = None) -> HistoryEntry:
        cursor = self.connection.execute(
            "INSERT INTO ticket_history (ticket_id, actor_id, action, old_value, "
            "new_value, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (ticket_id, actor_id, action, old_value, new_value, _now()),
        )
        self.connection.commit()
        row = self.connection.execute(
            "SELECT * FROM ticket_history WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
        return HistoryEntry.from_row(row)

    def list_history(self, ticket_id: int) -> list[HistoryEntry]:
        rows = self.connection.execute(
            "SELECT * FROM ticket_history WHERE ticket_id = ? "
            "ORDER BY created_at, id",
            (ticket_id,),
        ).fetchall()
        return [HistoryEntry.from_row(row) for row in rows]

    def count(self) -> int:
        return self.connection.execute(
            "SELECT COUNT(*) AS total FROM tickets"
        ).fetchone()["total"]
