"""Тесты бизнес-логики заявок."""

import unittest

from src.models.ticket import TicketStatus
from src.models.user import Role
from src.utils.exceptions import (
    ConflictError,
    NotFoundError,
    PermissionDenied,
    ValidationError,
)
from tests.base import AppTestCase


class TicketValidationTests(AppTestCase):
    pass


_VALIDATION_CASES = [
    ("subject_empty", dict(subject="")),
    ("subject_short", dict(subject="ab")),
    ("subject_long", dict(subject="a" * 121)),
    ("description_empty", dict(description="")),
    ("description_short", dict(description="abc")),
    ("category_invalid", dict(category="Неизвестная категория")),
    ("priority_invalid", dict(priority="CRITICAL")),
]


def _make_validation_test(kwargs):
    def test(self):
        client = self.make_client()
        with self.assertRaises(ValidationError):
            self.make_ticket(author=client, **kwargs)
    return test


for _name, _kwargs in _VALIDATION_CASES:
    setattr(TicketValidationTests, f"test_{_name}", _make_validation_test(_kwargs))


class TicketServiceTests(AppTestCase):
    def test_create_sets_new_status(self):
        ticket = self.make_ticket()
        self.assertEqual(ticket.status, TicketStatus.NEW)
        self.assertIsNone(ticket.assignee_id)
        self.assertEqual(ticket.status_label, "Новая")

    def test_create_writes_history(self):
        ticket = self.make_ticket()
        history = self.services.tickets.history(
            self.services.auth.get_user(ticket.author_id), ticket.id
        )
        self.assertEqual(history[0].action, "Создана заявка")

    def test_client_sees_only_own(self):
        first = self.make_client(login="client1", email="c1@example.com")
        second = self.make_client(login="client2", email="c2@example.com")
        self.make_ticket(author=first, subject="Заявка первого")
        self.make_ticket(author=second, subject="Заявка второго")
        tickets = self.services.tickets.list_tickets(first)
        self.assertEqual([t.subject for t in tickets], ["Заявка первого"])

    def test_staff_sees_all(self):
        admin = self.make_admin()
        specialist = self.make_specialist(admin=admin)
        first = self.make_client(login="client1", email="c1@example.com")
        second = self.make_client(login="client2", email="c2@example.com")
        self.make_ticket(author=first, subject="Первая")
        self.make_ticket(author=second, subject="Вторая")
        self.assertEqual(len(self.services.tickets.list_tickets(specialist)), 2)

    def test_foreign_ticket_hidden(self):
        first = self.make_client(login="client1", email="c1@example.com")
        second = self.make_client(login="client2", email="c2@example.com")
        ticket = self.make_ticket(author=first)
        with self.assertRaises(NotFoundError):
            self.services.tickets.get_ticket(second, ticket.id)

    def test_missing_ticket(self):
        client = self.make_client()
        with self.assertRaises(NotFoundError):
            self.services.tickets.get_ticket(client, 999)

    def test_filter_by_status(self):
        client = self.make_client()
        first = self.make_ticket(author=client, subject="Новая")
        second = self.make_ticket(author=client, subject="В работе")
        self.services.tickets.take(self.make_specialist(), second.id)
        result = self.services.tickets.list_tickets(client, status="IN_PROGRESS")
        self.assertEqual([t.id for t in result], [second.id])

    def test_filter_invalid_status(self):
        client = self.make_client()
        with self.assertRaises(ValidationError):
            self.services.tickets.list_tickets(client, status="DONE")

    def test_search_by_subject(self):
        client = self.make_client()
        self.make_ticket(author=client, subject="Проблема с почтой")
        self.make_ticket(author=client, subject="Проблема с принтером")
        result = self.services.tickets.list_tickets(client, search="почт")
        self.assertEqual(len(result), 1)

    def test_search_wildcard_is_literal(self):
        client = self.make_client()
        self.make_ticket(author=client, subject="Скидка 100%")
        self.make_ticket(author=client, subject="Обычная заявка")
        result = self.services.tickets.list_tickets(client, search="%")
        self.assertEqual([t.subject for t in result], ["Скидка 100%"])

    def test_take_by_specialist(self):
        ticket = self.make_ticket()
        specialist = self.make_specialist()
        updated = self.services.tickets.take(specialist, ticket.id)
        self.assertEqual(updated.status, TicketStatus.IN_PROGRESS)
        self.assertEqual(updated.assignee_id, specialist.id)

    def test_take_by_client_denied(self):
        client = self.make_client()
        ticket = self.make_ticket(author=client)
        with self.assertRaises(PermissionDenied):
            self.services.tickets.take(client, ticket.id)

    def test_take_requires_new(self):
        ticket = self.make_ticket()
        specialist = self.make_specialist()
        self.services.tickets.take(specialist, ticket.id)
        with self.assertRaises(ConflictError):
            self.services.tickets.take(specialist, ticket.id)

    def test_assign_to_specialist(self):
        admin = self.make_admin()
        specialist = self.make_specialist(admin=admin)
        ticket = self.make_ticket()
        updated = self.services.tickets.assign(admin, ticket.id, specialist.id)
        self.assertEqual(updated.assignee_id, specialist.id)
        self.assertEqual(updated.status, TicketStatus.IN_PROGRESS)

    def test_assign_to_client_denied(self):
        admin = self.make_admin()
        client = self.make_client()
        ticket = self.make_ticket(author=client)
        with self.assertRaises(ValidationError):
            self.services.tickets.assign(admin, ticket.id, client.id)

    def test_assign_closed_denied(self):
        client = self.make_client()
        specialist = self.make_specialist()
        ticket = self.make_ticket(author=client)
        self.services.tickets.take(specialist, ticket.id)
        self.services.tickets.resolve(specialist, ticket.id)
        self.services.tickets.confirm(client, ticket.id)
        with self.assertRaises(ConflictError):
            self.services.tickets.assign(specialist, ticket.id, specialist.id)

    def test_resolve(self):
        ticket = self.make_ticket()
        specialist = self.make_specialist()
        self.services.tickets.take(specialist, ticket.id)
        updated = self.services.tickets.resolve(specialist, ticket.id)
        self.assertEqual(updated.status, TicketStatus.RESOLVED)

    def test_resolve_requires_in_progress(self):
        ticket = self.make_ticket()
        specialist = self.make_specialist()
        with self.assertRaises(ConflictError):
            self.services.tickets.resolve(specialist, ticket.id)

    def test_resolve_by_client_denied(self):
        client = self.make_client()
        ticket = self.make_ticket(author=client)
        with self.assertRaises(PermissionDenied):
            self.services.tickets.resolve(client, ticket.id)

    def test_confirm_by_author(self):
        client = self.make_client()
        specialist = self.make_specialist()
        ticket = self.make_ticket(author=client)
        self.services.tickets.take(specialist, ticket.id)
        self.services.tickets.resolve(specialist, ticket.id)
        updated = self.services.tickets.confirm(client, ticket.id)
        self.assertEqual(updated.status, TicketStatus.CLOSED)

    def test_confirm_by_other_client_hidden(self):
        first = self.make_client(login="client1", email="c1@example.com")
        second = self.make_client(login="client2", email="c2@example.com")
        specialist = self.make_specialist()
        ticket = self.make_ticket(author=first)
        self.services.tickets.take(specialist, ticket.id)
        self.services.tickets.resolve(specialist, ticket.id)
        with self.assertRaises(NotFoundError):
            self.services.tickets.confirm(second, ticket.id)

    def test_confirm_requires_resolved(self):
        client = self.make_client()
        ticket = self.make_ticket(author=client)
        with self.assertRaises(ConflictError):
            self.services.tickets.confirm(client, ticket.id)

    def test_return_to_work(self):
        client = self.make_client()
        specialist = self.make_specialist()
        ticket = self.make_ticket(author=client)
        self.services.tickets.take(specialist, ticket.id)
        self.services.tickets.resolve(specialist, ticket.id)
        updated = self.services.tickets.return_to_work(specialist, ticket.id)
        self.assertEqual(updated.status, TicketStatus.IN_PROGRESS)

    def test_return_by_owner(self):
        client = self.make_client()
        specialist = self.make_specialist()
        ticket = self.make_ticket(author=client)
        self.services.tickets.take(specialist, ticket.id)
        self.services.tickets.resolve(specialist, ticket.id)
        updated = self.services.tickets.return_to_work(client, ticket.id)
        self.assertEqual(updated.status, TicketStatus.IN_PROGRESS)

    def test_internal_note_staff(self):
        ticket = self.make_ticket()
        specialist = self.make_specialist()
        self.services.tickets.add_internal_note(specialist, ticket.id, "Внутренняя")
        comments = self.services.tickets.comments(specialist, ticket.id)
        self.assertTrue(comments[-1].is_internal)

    def test_internal_note_client_denied(self):
        client = self.make_client()
        ticket = self.make_ticket(author=client)
        with self.assertRaises(PermissionDenied):
            self.services.tickets.add_internal_note(client, ticket.id, "Тайна")

    def test_client_comment(self):
        client = self.make_client()
        ticket = self.make_ticket(author=client)
        self.services.tickets.add_comment(client, ticket.id, "Уточняю детали")
        comments = self.services.tickets.comments(client, ticket.id)
        self.assertEqual(comments[-1].text, "Уточняю детали")

    def test_internal_hidden_from_client(self):
        client = self.make_client()
        specialist = self.make_specialist()
        ticket = self.make_ticket(author=client)
        self.services.tickets.add_internal_note(specialist, ticket.id, "Скрыто")
        self.services.tickets.add_comment(client, ticket.id, "Открыто")
        comments = self.services.tickets.comments(client, ticket.id)
        self.assertEqual([c.text for c in comments], ["Открыто"])
        history = [e.action for e in self.services.tickets.history(client, ticket.id)]
        self.assertNotIn("Добавлена внутренняя заметка", history)

    def test_history_records_all_steps(self):
        client = self.make_client()
        specialist = self.make_specialist()
        ticket = self.make_ticket(author=client)
        self.services.tickets.take(specialist, ticket.id)
        self.services.tickets.resolve(specialist, ticket.id)
        self.services.tickets.confirm(client, ticket.id)
        actions = [entry.action for entry in self.services.tickets.history(client, ticket.id)]
        self.assertIn("Взята в работу", actions)
        self.assertIn("Заявка решена", actions)
        self.assertIn("Решение подтверждено", actions)

    def test_available_actions_client(self):
        client = self.make_client()
        ticket = self.make_ticket(author=client)
        actions = self.services.tickets.available_actions(client, ticket)
        self.assertFalse(actions["can_take"])
        self.assertFalse(actions["can_internal"])
        self.assertFalse(actions["can_confirm"])

    def test_available_actions_staff(self):
        ticket = self.make_ticket()
        specialist = self.make_specialist()
        actions = self.services.tickets.available_actions(specialist, ticket)
        self.assertTrue(actions["can_take"])
        self.assertTrue(actions["can_assign"])
        self.assertTrue(actions["can_internal"])


if __name__ == "__main__":
    unittest.main()
