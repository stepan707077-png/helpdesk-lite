"""Тесты регистрации, аутентификации и управления пользователями."""

import unittest

from src.models.user import Role
from src.utils.exceptions import (
    AuthenticationError,
    ConflictError,
    NotFoundError,
    PermissionDenied,
    ValidationError,
)
from tests.base import AppTestCase, CLIENT_PASSWORD


class UserValidationTests(AppTestCase):
    pass


_VALIDATION_CASES = [
    ("login_empty", lambda s: s.auth.register("", "Имя", "a@b.ru", "Pass1234")),
    ("login_short", lambda s: s.auth.register("ab", "Имя", "a@b.ru", "Pass1234")),
    ("login_long", lambda s: s.auth.register("a" * 33, "Имя", "a@b.ru", "Pass1234")),
    ("login_space", lambda s: s.auth.register("bad login", "Имя", "a@b.ru", "Pass1234")),
    ("login_dash", lambda s: s.auth.register("bad-login", "Имя", "a@b.ru", "Pass1234")),
    ("login_cyrillic", lambda s: s.auth.register("логин", "Имя", "a@b.ru", "Pass1234")),
    ("password_empty", lambda s: s.auth.register("user1", "Имя", "a@b.ru", "")),
    ("password_short", lambda s: s.auth.register("user1", "Имя", "a@b.ru", "Ab1")),
    ("password_no_letter", lambda s: s.auth.register("user1", "Имя", "a@b.ru", "12345678")),
    ("password_no_digit", lambda s: s.auth.register("user1", "Имя", "a@b.ru", "password")),
    ("password_long", lambda s: s.auth.register("user1", "Имя", "a@b.ru", "a" * 128 + "1")),
    ("email_empty", lambda s: s.auth.register("user1", "Имя", "", "Pass1234")),
    ("email_no_at", lambda s: s.auth.register("user1", "Имя", "abc", "Pass1234")),
    ("email_no_domain", lambda s: s.auth.register("user1", "Имя", "a@b", "Pass1234")),
    ("email_space", lambda s: s.auth.register("user1", "Имя", "a b@c.ru", "Pass1234")),
    ("email_short", lambda s: s.auth.register("user1", "Имя", "a@b", "Pass1234")),
    ("name_empty", lambda s: s.auth.register("user1", "", "a@b.ru", "Pass1234")),
    ("name_short", lambda s: s.auth.register("user1", "A", "a@b.ru", "Pass1234")),
]


def _make_validation_test(call):
    def test(self):
        with self.assertRaises(ValidationError):
            call(self.services)
    return test


for _name, _call in _VALIDATION_CASES:
    setattr(UserValidationTests, f"test_{_name}", _make_validation_test(_call))


class AuthenticationTests(AppTestCase):
    def test_register_success(self):
        user = self.make_client()
        self.assertEqual(user.login, "client")
        self.assertEqual(user.role, Role.CLIENT)
        self.assertTrue(user.is_active)

    def test_register_duplicate_login(self):
        self.make_client()
        with self.assertRaises(ConflictError):
            self.make_client(email="other@example.com")

    def test_register_duplicate_login_case_insensitive(self):
        self.make_client(login="Client")
        with self.assertRaises(ConflictError):
            self.make_client(login="client", email="other@example.com")

    def test_password_is_hashed(self):
        user = self.make_client()
        stored = self.services.users.users.get_password_hash(user.id)
        self.assertNotIn(CLIENT_PASSWORD, stored)
        self.assertTrue(stored.startswith("pbkdf2_sha256$"))

    def test_authenticate_success(self):
        user = self.make_client()
        loaded = self.services.auth.authenticate("client", CLIENT_PASSWORD)
        self.assertEqual(loaded.id, user.id)

    def test_authenticate_wrong_password(self):
        self.make_client()
        with self.assertRaises(AuthenticationError):
            self.services.auth.authenticate("client", "Wrong123")

    def test_authenticate_unknown_login(self):
        with self.assertRaises(AuthenticationError):
            self.services.auth.authenticate("nobody", "Wrong123")

    def test_authenticate_blocked_user(self):
        admin = self.make_admin()
        client = self.make_client()
        self.services.users.set_active(admin, client.id, False)
        with self.assertRaises(AuthenticationError):
            self.services.auth.authenticate("client", CLIENT_PASSWORD)

    def test_bootstrap_admin_creates_admin(self):
        admin = self.make_admin()
        self.assertEqual(admin.role, Role.ADMINISTRATOR)
        self.assertTrue(admin.is_admin)


class UserManagementTests(AppTestCase):
    def test_list_requires_admin(self):
        client = self.make_client()
        with self.assertRaises(PermissionDenied):
            self.services.users.list_users(client)

    def test_admin_creates_user(self):
        admin = self.make_admin()
        user = self.services.users.create_user(
            admin, "spec2", "Спец Два", "spec2@example.com", "Spec12345", "specialist"
        )
        self.assertEqual(user.role, Role.SPECIALIST)

    def test_admin_create_invalid_role(self):
        admin = self.make_admin()
        with self.assertRaises(ValidationError):
            self.services.users.create_user(
                admin, "spec2", "Спец", "s@example.com", "Spec12345", "superuser"
            )

    def test_admin_updates_profile(self):
        admin = self.make_admin()
        client = self.make_client()
        updated = self.services.users.update_profile(
            admin, client.id, "Новое Имя", "new@example.com"
        )
        self.assertEqual(updated.name, "Новое Имя")
        self.assertEqual(updated.email, "new@example.com")

    def test_admin_update_invalid_email(self):
        admin = self.make_admin()
        client = self.make_client()
        with self.assertRaises(ValidationError):
            self.services.users.update_profile(admin, client.id, "Имя", "bad-email")

    def test_change_role(self):
        admin = self.make_admin()
        client = self.make_client()
        updated = self.services.users.change_role(admin, client.id, "specialist")
        self.assertEqual(updated.role, Role.SPECIALIST)

    def test_change_role_invalid(self):
        admin = self.make_admin()
        client = self.make_client()
        with self.assertRaises(ValidationError):
            self.services.users.change_role(admin, client.id, "root")

    def test_last_admin_cannot_be_demoted(self):
        admin = self.make_admin()
        with self.assertRaises(ConflictError):
            self.services.users.change_role(admin, admin.id, "client")

    def test_set_active_blocks_login(self):
        admin = self.make_admin()
        client = self.make_client()
        self.services.users.set_active(admin, client.id, False)
        with self.assertRaises(AuthenticationError):
            self.services.auth.authenticate("client", CLIENT_PASSWORD)

    def test_cannot_block_self(self):
        admin = self.make_admin()
        with self.assertRaises(ConflictError):
            self.services.users.set_active(admin, admin.id, False)

    def test_cannot_block_last_admin(self):
        first = self.make_admin()
        second = self.services.users.create_user(
            first, "admin2", "Второй", "admin2@example.com", "Admin12345", "administrator"
        )
        self.services.users.change_role(first, first.id, "specialist")
        with self.assertRaises(ConflictError):
            self.services.users.set_active(second, second.id, False)

    def test_unknown_user_not_found(self):
        admin = self.make_admin()
        with self.assertRaises(NotFoundError):
            self.services.users.get(admin, 999)


if __name__ == "__main__":
    unittest.main()
