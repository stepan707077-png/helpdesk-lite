"""Наполнение базы демонстрационными данными.

Запуск из корня проекта:
    python -m scripts.seed_demo

Скрипт идемпотентен: существующие логины пропускаются, повторный запуск
не создаёт дубликаты. Пароли демонстрационных учётных записей выводятся
в консоль и предназначены только для локального показа.
"""

import sys
from contextlib import closing

from src.config import load_settings
from src.container import build_services
from src.utils.database import connect, init_schema
from src.utils.exceptions import ConflictError, HelpDeskError

ADMIN = ("admin", "Администратор Системы", "admin@example.com", "Admin12345")
SPECIALIST = ("spec", "Пётр Петров", "petrov@example.com", "Spec12345")
SPECIALIST_2 = ("spec2", "Анна Смирнова", "smirnova@example.com", "Spec12345")
CLIENT = ("client", "Иван Иванов", "ivanov@example.com", "Client123")
CLIENT_2 = ("client2", "Мария Кузнецова", "kuznetsova@example.com", "Client123")

TICKETS = [
    ("Не открывается корпоративная почта", "После обновления Outlook при входе появляется ошибка 0x8004010F. Почта не синхронизируется.", "Почта", "HIGH"),
    ("Не печатает сетевой принтер", "Принтер в кабинете 214 отображается в сети, но задания остаются в очереди.", "Оборудование", "NORMAL"),
    ("Нет доступа к папке отдела", "Сетевой диск S: не подключается, запрашивает учётные данные повторно.", "Доступ", "HIGH"),
    ("Медленно работает 1С", "Открытие документа занимает больше двух минут, особенно в конце дня.", "Программное обеспечение", "NORMAL"),
    ("Забыл пароль от учётной записи", "Не получается войти в домен после отпуска, пароль не подходит.", "Доступ", "LOW"),
    ("Не запускается VPN-клиент", "После установки обновления клиент закрывается сразу после старта.", "Программное обеспечение", "NORMAL"),
]


def _get_or_create(services, credentials, role):
    login, name, email, password = credentials
    existing = services.auth.users.get_by_login(login)
    if existing:
        return existing, False
    if role == "administrator":
        user = services.auth.bootstrap_admin(login, name, email, password)
    elif role == "specialist":
        admin, _ = _get_or_create(services, ADMIN, "administrator")
        user = services.users.create_user(admin, login, name, email, password, role)
    else:
        user = services.auth.register(login, name, email, password)
    return user, True


def seed() -> int:
    settings = load_settings()
    with closing(connect(settings.database_path)) as connection:
        init_schema(connection)
        services = build_services(connection, settings)

        admin, created_admin = _get_or_create(services, ADMIN, "administrator")
        specialist, created_specialist = _get_or_create(services, SPECIALIST, "specialist")
        _get_or_create(services, SPECIALIST_2, "specialist")
        client, created_client = _get_or_create(services, CLIENT, "client")
        client2, _ = _get_or_create(services, CLIENT_2, "client")
        spec2 = services.auth.users.get_by_login(SPECIALIST_2[0])

        tickets = services.tickets.list_tickets(admin)
        existing_subjects = {ticket.subject for ticket in tickets}
        created_tickets = 0

        for index, (subject, description, category, priority) in enumerate(TICKETS):
            if subject in existing_subjects:
                continue
            author = client if index % 2 == 0 else client2
            ticket = services.tickets.create_ticket(
                author, subject, description, category, priority
            )
            created_tickets += 1
            if index == 0:
                services.tickets.take(specialist, ticket.id)
                services.tickets.add_comment(
                    specialist, ticket.id,
                    "Проверяю профиль Outlook и настройки Exchange. Уточните, ошибка появляется на всех компьютерах?",
                    False,
                )
                services.tickets.add_internal_note(
                    specialist, ticket.id,
                    "Похоже на истёкший сертификат Exchange. Проверить срок действия на сервере.",
                )
            elif index == 1:
                services.tickets.take(spec2, ticket.id)
                services.tickets.resolve(spec2, ticket.id)
                services.tickets.add_comment(
                    spec2, ticket.id,
                    "Очередь печати очищена, драйвер переустановлен. Проверьте печать, пожалуйста.",
                    False,
                )
            elif index == 2:
                services.tickets.take(specialist, ticket.id)
                services.tickets.resolve(specialist, ticket.id)
                services.tickets.confirm(author, ticket.id)
            elif index == 3:
                services.tickets.take(spec2, ticket.id)
            elif index == 4:
                services.tickets.take(specialist, ticket.id)
                services.tickets.resolve(specialist, ticket.id)
            elif index == 5:
                services.tickets.take(specialist, ticket.id)
                services.tickets.add_internal_note(
                    specialist, ticket.id,
                    "Передано сетевому администратору: проблема на стороне шлюза.",
                )

        connection.commit()

    print("Демонстрационные данные готовы.")
    if created_admin:
        print(f"  администратор: {ADMIN[0]} / {ADMIN[3]}")
    if created_specialist:
        print(f"  специалист:    {SPECIALIST[0]} / {SPECIALIST[3]}")
        print(f"  специалист:    {SPECIALIST_2[0]} / {SPECIALIST_2[3]}")
    if created_client:
        print(f"  клиент:        {CLIENT[0]} / {CLIENT[3]}")
        print(f"  клиент:        {CLIENT_2[0]} / {CLIENT_2[3]}")
    print(f"  создано заявок: {created_tickets}")
    print("Смените демонстрационные пароли перед реальной эксплуатацией.")
    return 0


def main() -> int:
    try:
        return seed()
    except HelpDeskError as error:
        print(f"Ошибка: {error.message}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
