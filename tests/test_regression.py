"""Регрессионные тесты по ранее исправленным дефектам."""

import unittest

from src.utils.exceptions import ConflictError
from tests.base import AppTestCase


class RegressionTests(AppTestCase):
    def test_bug_001_huge_ticket_id_does_not_crash(self):
        self.make_client()
        self.login("client")
        response = self.client.get("/tickets/999999999999999999999")
        self.assertLess(response.status_code, 500)

    def test_bug_002_wrong_method_returns_405(self):
        response = self.client.get("/logout")
        self.assertEqual(response.status_code, 405)

    def test_bug_003_invalid_status_filter_no_server_error(self):
        self.make_client()
        self.login("client")
        response = self.client.get("/tickets?status=UNKNOWN")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Некорректный статус", response.get_data(as_text=True))

    def test_bug_004_duplicate_registration_no_server_error(self):
        self.make_client()
        response = self.client.post("/register", data={
            "login": "client", "name": "Другой пользователь",
            "email": "other@example.com", "password": "Other12345",
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("Логин уже занят", response.get_data(as_text=True))

    def test_bug_005_empty_subject_does_not_create_ticket(self):
        client = self.make_client()
        before = len(self.services.tickets.list_tickets(client))
        self.login("client")
        self.client.post("/tickets/new", data={
            "subject": "   ", "description": "Описание проблемы",
            "category": "Почта", "priority": "NORMAL",
        })
        self.assertEqual(len(self.services.tickets.list_tickets(client)), before)

    def test_bug_006_xss_is_escaped(self):
        client = self.make_client()
        ticket = self.make_ticket(
            author=client, subject="<script>alert(1)</script>"
        )
        self.login("client")
        body = self.client.get(f"/tickets/{ticket.id}").get_data(as_text=True)
        self.assertNotIn("<script>alert(1)</script>", body)
        self.assertIn("&lt;script&gt;", body)

    def test_bug_007_search_wildcard_not_expanded(self):
        client = self.make_client()
        self.make_ticket(author=client, subject="Скидка 50%")
        self.make_ticket(author=client, subject="Другая заявка")
        result = self.services.tickets.list_tickets(client, search="%")
        self.assertEqual(len(result), 1)

    def test_bug_008_last_admin_protected(self):
        admin = self.make_admin()
        with self.assertRaises(ConflictError):
            self.services.users.change_role(admin, admin.id, "client")


if __name__ == "__main__":
    unittest.main()
