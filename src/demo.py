"""Консольный демонстрационный сценарий без изменения рабочей базы."""

import tempfile
from contextlib import closing
from pathlib import Path

from src.container import build_services
from src.models.ticket import TicketStatus
from src.utils.database import connect, init_schema


def run_demo() -> int:
    with tempfile.TemporaryDirectory() as directory:
        database = Path(directory) / "demo.sqlite3"
        with closing(connect(database)) as connection:
            init_schema(connection)
            services = build_services(connection)

            admin = services.auth.bootstrap_admin(
                "admin", "Администратор", "admin@example.com", "Admin12345"
            )
            client = services.auth.register(
                "client", "Иван Иванов", "ivanov@example.com", "Client123"
            )
            specialist = services.users.create_user(
                admin, "spec", "Пётр Петров", "petrov@example.com",
                "Spec12345", "specialist"
            )

            ticket = services.tickets.create_ticket(
                client,
                "Не открывается корпоративная почта",
                "После обновления система выдаёт ошибку при входе в почтовый клиент.",
                "Почта",
                "HIGH",
            )
            print(f"[1] Клиент создал заявку №{ticket.id}: {ticket.subject} "
                  f"({ticket.status_label})")

            services.tickets.take(specialist, ticket.id)
            services.tickets.add_comment(
                specialist, ticket.id, "Проверяю настройки Exchange.", False
            )
            services.tickets.add_internal_note(
                specialist, ticket.id, "Похоже на истёкший сертификат."
            )
            services.tickets.resolve(specialist, ticket.id)
            print(f"[2] Специалист обработал заявку: {ticket.status_label} -> "
                  f"{TicketStatus.RESOLVED.value}")

            services.tickets.confirm(client, ticket.id)
            print("[3] Клиент подтвердил решение, заявка закрыта")

            history = services.tickets.history(client, ticket.id)
            print("[4] История действий:")
            for entry in history:
                print(f"    - {entry.action} ({entry.created_at})")
            print("[5] Демонстрация завершена. Рабочая база не изменялась.")
    return 0
