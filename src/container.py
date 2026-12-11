"""Сборка зависимостей приложения."""

from dataclasses import dataclass

from src.models.ticket_repository import TicketRepository
from src.models.user_repository import UserRepository
from src.services.auth_service import AuthService
from src.services.ticket_service import TicketService
from src.services.user_service import UserService


@dataclass
class Services:
    auth: AuthService
    users: UserService
    tickets: TicketService


def build_services(connection, settings=None) -> Services:
    users = UserRepository(connection)
    tickets = TicketRepository(connection)
    return Services(
        auth=AuthService(users),
        users=UserService(users),
        tickets=TicketService(tickets, users),
    )
