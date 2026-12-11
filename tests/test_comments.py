"""Тесты комментариев и внутренних заметок."""

import unittest

from src.utils.exceptions import ValidationError
from tests.base import AppTestCase


class CommentTests(AppTestCase):
    def test_comment_added_via_http(self):
        client = self.make_client()
        ticket = self.make_ticket(author=client)
        self.login("client")
        response = self.client.post(
            f"/tickets/{ticket.id}/comment",
            data={"text": "Уточняю: ошибка появляется утром."},
            follow_redirects=True,
        )
        self.assertIn("Комментарий добавлен", response.get_data(as_text=True))
        comments = self.services.tickets.comments(client, ticket.id)
        self.assertEqual(len(comments), 1)

    def test_empty_comment_rejected(self):
        client = self.make_client()
        ticket = self.make_ticket(author=client)
        with self.assertRaises(ValidationError):
            self.services.tickets.add_comment(client, ticket.id, "   ")

    def test_long_comment_rejected(self):
        client = self.make_client()
        ticket = self.make_ticket(author=client)
        with self.assertRaises(ValidationError):
            self.services.tickets.add_comment(client, ticket.id, "а" * 2001)

    def test_internal_comment_hidden_from_client_page(self):
        client = self.make_client()
        specialist = self.make_specialist()
        ticket = self.make_ticket(author=client)
        self.services.tickets.add_internal_note(
            specialist, ticket.id, "Секретная внутренняя заметка"
        )
        self.login("client")
        response = self.client.get(f"/tickets/{ticket.id}")
        self.assertNotIn("Секретная внутренняя заметка", response.get_data(as_text=True))

    def test_internal_comment_visible_to_staff(self):
        client = self.make_client()
        specialist = self.make_specialist()
        ticket = self.make_ticket(author=client)
        self.services.tickets.add_internal_note(
            specialist, ticket.id, "Заметка для специалистов"
        )
        self.login("spec", "Spec12345")
        response = self.client.get(f"/tickets/{ticket.id}")
        self.assertIn("Заметка для специалистов", response.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
