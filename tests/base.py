"""Общая основа тестов: временная база, приложение и помощники."""

import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from src.app import create_app
from src.config import Settings
from src.container import build_services
from src.utils.database import connect, init_schema

CLIENT_PASSWORD = "Client123"
SPECIALIST_PASSWORD = "Spec12345"
ADMIN_PASSWORD = "Admin12345"


class AppTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.settings = Settings(
            database_path=base / "test.sqlite3",
            secret_key="test-secret-key",
            session_timeout_minutes=30,
            log_dir=base / "logs",
            csrf_enabled=False,
            testing=True,
        )
        self.app = create_app(self.settings)
        self.client = self.app.test_client()
        self.connection = connect(self.settings.database_path)
        self.services = build_services(self.connection, self.settings)

    def tearDown(self):
        self.connection.close()
        self.tmp.cleanup()

    # --- пользователи -------------------------------------------------
    def make_admin(self, login="admin", name="Администратор",
                   email="admin@example.com"):
        return self.services.auth.bootstrap_admin(
            login, name, email, ADMIN_PASSWORD
        )

    def make_client(self, login="client", name="Иван Иванов",
                    email="client@example.com"):
        return self.services.auth.register(login, name, email, CLIENT_PASSWORD)

    def make_specialist(self, login="spec", name="Пётр Петров",
                        email="spec@example.com", admin=None):
        admin = admin or self.make_admin()
        return self.services.users.create_user(
            admin, login, name, email, SPECIALIST_PASSWORD, "specialist"
        )

    def login(self, login, password=CLIENT_PASSWORD, follow=True):
        return self.client.post(
            "/login", data={"login": login, "password": password},
            follow_redirects=follow,
        )

    # --- заявки -------------------------------------------------------
    def make_ticket(self, author=None, subject="Не работает почта",
                    description="После обновления появляется ошибка при входе.",
                    category="Почта", priority="NORMAL"):
        author = author or self.make_client()
        return self.services.tickets.create_ticket(
            author, subject, description, category, priority
        )
