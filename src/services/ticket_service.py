"""Бизнес-логика работы с заявками."""

from src.models.ticket import (
    CATEGORIES,
    STATUS_LABELS,
    Ticket,
    TicketPriority,
    TicketStatus,
)
from src.models.ticket_repository import TicketRepository
from src.models.user import Role, User
from src.models.user_repository import UserRepository
from src.utils.exceptions import (
    ConflictError,
    NotFoundError,
    PermissionDenied,
    ValidationError,
)
from src.utils.validators import (
    parse_id,
    validate_comment,
    validate_description,
    validate_subject,
)


class TicketService:
    def __init__(self, tickets: TicketRepository, users: UserRepository):
        self.tickets = tickets
        self.users = users

    def create_ticket(self, author: User, subject, description, category,
                      priority) -> Ticket:
        subject = validate_subject(subject)
        description = validate_description(description)
        if category not in CATEGORIES:
            raise ValidationError("Выберите корректную категорию", field="category")
        try:
            parsed_priority = TicketPriority(priority)
        except (TypeError, ValueError):
            raise ValidationError("Выберите корректный приоритет", field="priority") from None
        ticket = self.tickets.create(
            subject, description, category, parsed_priority, author.id
        )
        self.tickets.add_history(
            ticket.id, author.id, "Создана заявка",
            None, STATUS_LABELS[TicketStatus.NEW],
        )
        return ticket

    def list_tickets(self, user: User, status=None, search=None) -> list[Ticket]:
        parsed_status = None
        if status:
            try:
                parsed_status = TicketStatus(status)
            except ValueError:
                raise ValidationError("Некорректный статус фильтра") from None
        author_id = user.id if user.role == Role.CLIENT else None
        return self.tickets.list(parsed_status, search, author_id)

    def get_ticket(self, user: User, ticket_id: int) -> Ticket:
        try:
            ticket_id = parse_id(ticket_id)
        except ValidationError:
            raise NotFoundError("Заявка не найдена") from None
        ticket = self.tickets.get(ticket_id)
        if ticket is None:
            raise NotFoundError("Заявка не найдена")
        if user.role == Role.CLIENT and ticket.author_id != user.id:
            raise NotFoundError("Заявка не найдена")
        return ticket

    def add_comment(self, user: User, ticket_id: int, text,
                    internal: bool = False):
        ticket = self.get_ticket(user, ticket_id)
        text = validate_comment(text)
        if internal and user.role == Role.CLIENT:
            raise PermissionDenied("Клиент не может оставлять внутренние заметки")
        self.tickets.add_comment(ticket.id, user.id, text, internal)
        action = "Добавлена внутренняя заметка" if internal else "Добавлен комментарий"
        self.tickets.add_history(ticket.id, user.id, action)
        return ticket

    def take(self, user: User, ticket_id: int) -> Ticket:
        if not user.is_staff:
            raise PermissionDenied("Взять заявку в работу может только специалист")
        ticket = self.get_ticket(user, ticket_id)
        if ticket.status != TicketStatus.NEW:
            raise ConflictError("Взять в работу можно только новую заявку")
        updated = self.tickets.assign(ticket.id, user.id, TicketStatus.IN_PROGRESS)
        self.tickets.add_history(
            ticket.id, user.id, "Взята в работу",
            STATUS_LABELS[ticket.status], STATUS_LABELS[TicketStatus.IN_PROGRESS],
        )
        return updated

    def assign(self, user: User, ticket_id: int, assignee_id: int) -> Ticket:
        if not user.is_staff:
            raise PermissionDenied("Назначать исполнителя может только специалист")
        ticket = self.get_ticket(user, ticket_id)
        assignee = self.users.get(assignee_id)
        if assignee is None or not assignee.is_active or not assignee.is_staff:
            raise ValidationError("Исполнитель должен быть активным специалистом")
        if ticket.status not in (TicketStatus.NEW, TicketStatus.IN_PROGRESS):
            raise ConflictError("Нельзя назначить исполнителя для закрытой заявки")
        old = STATUS_LABELS[ticket.status]
        updated = self.tickets.assign(ticket.id, assignee.id, TicketStatus.IN_PROGRESS)
        self.tickets.add_history(
            ticket.id, user.id, f"Назначен исполнитель: {assignee.name}",
            old, STATUS_LABELS[TicketStatus.IN_PROGRESS],
        )
        return updated

    def resolve(self, user: User, ticket_id: int) -> Ticket:
        if not user.is_staff:
            raise PermissionDenied("Решить заявку может только специалист")
        ticket = self.get_ticket(user, ticket_id)
        if ticket.status != TicketStatus.IN_PROGRESS:
            raise ConflictError("Решить можно только заявку в работе")
        updated = self.tickets.update_status(ticket.id, TicketStatus.RESOLVED)
        self.tickets.add_history(
            ticket.id, user.id, "Заявка решена",
            STATUS_LABELS[ticket.status], STATUS_LABELS[TicketStatus.RESOLVED],
        )
        return updated

    def confirm(self, user: User, ticket_id: int) -> Ticket:
        ticket = self.get_ticket(user, ticket_id)
        if user.role == Role.CLIENT and ticket.author_id != user.id:
            raise PermissionDenied("Подтвердить решение может только автор заявки")
        if ticket.status != TicketStatus.RESOLVED:
            raise ConflictError("Подтвердить можно только решённую заявку")
        updated = self.tickets.update_status(ticket.id, TicketStatus.CLOSED)
        self.tickets.add_history(
            ticket.id, user.id, "Решение подтверждено",
            STATUS_LABELS[ticket.status], STATUS_LABELS[TicketStatus.CLOSED],
        )
        return updated

    def return_to_work(self, user: User, ticket_id: int) -> Ticket:
        ticket = self.get_ticket(user, ticket_id)
        if user.role == Role.CLIENT and ticket.author_id != user.id:
            raise PermissionDenied("Вернуть заявку может только автор или специалист")
        if ticket.status != TicketStatus.RESOLVED:
            raise ConflictError("Вернуть в работу можно только решённую заявку")
        updated = self.tickets.update_status(ticket.id, TicketStatus.IN_PROGRESS)
        self.tickets.add_history(
            ticket.id, user.id, "Заявка возвращена в работу",
            STATUS_LABELS[ticket.status], STATUS_LABELS[TicketStatus.IN_PROGRESS],
        )
        return updated

    def add_internal_note(self, user: User, ticket_id: int, text) -> Ticket:
        if not user.is_staff:
            raise PermissionDenied("Внутренние заметки доступны только специалистам")
        return self.add_comment(user, ticket_id, text, internal=True)

    def history(self, user: User, ticket_id: int):
        self.get_ticket(user, ticket_id)
        entries = self.tickets.list_history(ticket_id)
        if user.role == Role.CLIENT:
            entries = [
                entry for entry in entries
                if entry.action != "Добавлена внутренняя заметка"
            ]
        return entries

    def comments(self, user: User, ticket_id: int):
        ticket = self.get_ticket(user, ticket_id)
        return self.tickets.list_comments(ticket.id, include_internal=user.is_staff)

    def available_actions(self, user: User, ticket: Ticket) -> dict:
        is_owner = ticket.author_id == user.id
        return {
            "can_take": user.is_staff and ticket.status == TicketStatus.NEW,
            "can_assign": user.is_staff and ticket.status in (
                TicketStatus.NEW, TicketStatus.IN_PROGRESS
            ),
            "can_resolve": user.is_staff and ticket.status == TicketStatus.IN_PROGRESS,
            "can_confirm": ticket.status == TicketStatus.RESOLVED and (
                is_owner or user.role == Role.ADMINISTRATOR
            ),
            "can_return": ticket.status == TicketStatus.RESOLVED and (
                is_owner or user.is_staff
            ),
            "can_internal": user.is_staff,
        }

    def user_name(self, user_id) -> str:
        user = self.users.get(user_id)
        return user.name if user else "—"

    def staff_list(self) -> list[User]:
        return self.users.list_staff()
