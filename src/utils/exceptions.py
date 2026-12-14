"""Доменные исключения HelpDeskLite."""


class HelpDeskError(Exception):
    """Базовое исключение приложения с HTTP-кодом и текстом для пользователя."""

    status_code = 400
    default_message = "Ошибка выполнения операции"

    def __init__(self, message=None, *, field=None):
        self.message = message or self.default_message
        self.field = field
        super().__init__(self.message)


class ValidationError(HelpDeskError):
    status_code = 400
    default_message = "Некорректные данные"


class AuthenticationError(HelpDeskError):
    status_code = 401
    default_message = "Требуется авторизация"


class PermissionDenied(HelpDeskError):
    status_code = 403
    default_message = "Недостаточно прав"


class NotFoundError(HelpDeskError):
    status_code = 404
    default_message = "Объект не найден"


class ConflictError(HelpDeskError):
    status_code = 409
    default_message = "Конфликт данных"
