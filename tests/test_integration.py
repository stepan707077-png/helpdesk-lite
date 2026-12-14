"""Интеграционные тесты HTTP-маршрутов."""

import unittest
from dataclasses import replace

from src.app import create_app
from src.models.ticket import TicketStatus
from tests.base import (
    ADMIN_PASSWORD,
    CLIENT_PASSWORD,
    SPECIALIST_PASSWORD,
    AppTestCase,
)


class HttpTests(AppTestCase):
    def test_register_post_creates_user(self):
        response = self.client.post("/register", data={
            "login": "newuser", "name": "Новый Пользователь",
            "email": "new@example.com", "password": "Newuser123",
        }, follow_redirects=True)
        self.assertIn("Регистрация завершена", response.get_data(as_text=True))
        self.assertIsNotNone(self.services.users.users.get_by_login("newuser"))

    def test_register_duplicate_shows_error(self):
        self.make_client()
        response = self.client.post("/register", data={
            "login": "client", "name": "Другой",
            "email": "other@example.com", "password": "Newuser123",
        })
        self.assertIn("Логин уже занят", response.get_data(as_text=True))

    def test_login_success(self):
        self.make_client()
        response = self.login("client")
        self.assertIn("Добро пожаловать", response.get_data(as_text=True))

    def test_login_wrong_password(self):
        self.make_client()
        response = self.login("client", password="Wrong123")
        self.assertIn("Неверный логин или пароль", response.get_data(as_text=True))

    def test_logout(self):
        self.make_client()
        self.login("client")
        response = self.client.post("/logout", follow_redirects=True)
        self.assertIn("Вы вышли из системы", response.get_data(as_text=True))

    def test_tickets_requires_login(self):
        response = self.client.get("/tickets")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])

    def test_tickets_list_shows_ticket(self):
        client = self.make_client()
        self.make_ticket(author=client, subject="Проблема с VPN")
        self.login("client")
        response = self.client.get("/tickets")
        self.assertIn("Проблема с VPN", response.get_data(as_text=True))

    def test_ticket_create_post(self):
        self.make_client()
        self.login("client")
        response = self.client.post("/tickets/new", data={
            "subject": "Не работает мышь",
            "description": "Курсор не двигается после подключения.",
            "category": "Оборудование",
            "priority": "HIGH",
        }, follow_redirects=True)
        body = response.get_data(as_text=True)
        self.assertIn("Заявка создана", body)
        self.assertIn("Не работает мышь", body)

    def test_ticket_create_validation(self):
        self.make_client()
        self.login("client")
        response = self.client.post("/tickets/new", data={
            "subject": "", "description": "Описание проблемы",
            "category": "Почта", "priority": "NORMAL",
        })
        self.assertIn("не может быть пустым", response.get_data(as_text=True))

    def test_ticket_detail(self):
        client = self.make_client()
        ticket = self.make_ticket(author=client, subject="Детальная страница")
        self.login("client")
        response = self.client.get(f"/tickets/{ticket.id}")
        self.assertIn("Детальная страница", response.get_data(as_text=True))
        self.assertIn("История изменений", response.get_data(as_text=True))

    def test_foreign_ticket_redirect(self):
        first = self.make_client(login="client1", email="c1@example.com")
        self.make_client(login="client2", email="c2@example.com")
        ticket = self.make_ticket(author=first)
        self.login("client2")
        response = self.client.get(f"/tickets/{ticket.id}")
        self.assertEqual(response.status_code, 302)

    def test_admin_users_page(self):
        self.make_admin()
        self.login("admin", ADMIN_PASSWORD)
        response = self.client.get("/users")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Пользователи", response.get_data(as_text=True))

    def test_client_users_forbidden(self):
        self.make_client()
        self.login("client")
        response = self.client.get("/users")
        self.assertEqual(response.status_code, 403)

    def test_full_ticket_flow_over_http(self):
        client = self.make_client()
        ticket = self.make_ticket(author=client)
        admin = self.services.users.users.get_by_login("admin") or self.make_admin()
        specialist = self.make_specialist(admin=admin)

        self.login("spec", SPECIALIST_PASSWORD)
        self.client.post(f"/tickets/{ticket.id}/take", follow_redirects=True)
        self.client.post(f"/tickets/{ticket.id}/resolve", follow_redirects=True)
        self.client.post("/logout")

        self.login("client")
        response = self.client.post(
            f"/tickets/{ticket.id}/confirm", follow_redirects=True
        )
        self.assertIn("Решение подтверждено", response.get_data(as_text=True))

        stored = self.services.tickets.get_ticket(client, ticket.id)
        self.assertEqual(stored.status, TicketStatus.CLOSED)

    def test_csrf_blocks_post_without_token(self):
        settings = replace(self.settings, csrf_enabled=True)
        app = create_app(settings)
        client = app.test_client()
        response = client.post("/login", data={"login": "x", "password": "y"})
        self.assertEqual(response.status_code, 403)

    def test_missing_page_404(self):
        response = self.client.get("/no-such-page")
        self.assertEqual(response.status_code, 404)
        self.assertIn("Страница не найдена", response.get_data(as_text=True))

    def test_search_over_http(self):
        client = self.make_client()
        self.make_ticket(author=client, subject="Проблема с почтой")
        self.make_ticket(author=client, subject="Проблема с принтером")
        self.login("client")
        response = self.client.get("/tickets?search=почт")
        body = response.get_data(as_text=True)
        self.assertIn("Проблема с почтой", body)
        self.assertNotIn("Проблема с принтером", body)


if __name__ == "__main__":
    unittest.main()
