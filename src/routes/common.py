"""Общие функции маршрутов: доступ к сервисам, вход, CSRF, роли."""

import hmac
from functools import wraps

from flask import abort, current_app, flash, g, redirect, request, session, url_for

from src.utils.exceptions import HelpDeskError
from src.utils.security import generate_token


def get_services():
    return g.services


def current_user():
    return g.get("user")


def csrf_token() -> str:
    token = session.get("csrf_token")
    if not token:
        token = generate_token()
        session["csrf_token"] = token
    return token


def verify_csrf() -> None:
    if not current_app.config.get("CSRF_ENABLED", True):
        return
    if request.method != "POST":
        return
    sent = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token", "")
    expected = session.get("csrf_token", "")
    if not expected or not sent or not hmac.compare_digest(sent, expected):
        abort(403, description="Форма устарела. Обновите страницу и повторите действие.")


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if current_user() is None:
            flash("Для выполнения действия войдите в систему", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapper


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            user = current_user()
            if user is None:
                flash("Для выполнения действия войдите в систему", "warning")
                return redirect(url_for("auth.login", next=request.path))
            if user.role not in roles:
                abort(403, description="Недостаточно прав для выполнения действия")
            return view(*args, **kwargs)

        return wrapper

    return decorator


def handle_action(call, success_message: str):
    """Выполнить действие, превратив доменную ошибку в сообщение."""
    try:
        call()
        flash(success_message, "success")
    except HelpDeskError as error:
        flash(error.message, "error")
    return None
