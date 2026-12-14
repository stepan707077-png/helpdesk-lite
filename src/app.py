"""Фабрика Flask-приложения HelpDeskLite."""

import time
from contextlib import closing

from flask import Flask, g, redirect, render_template, request, session, url_for
from werkzeug.exceptions import HTTPException

from src.config import load_settings
from src.container import build_services
from src.models.user import ROLE_LABELS, Role
from src.models.ticket import PRIORITY_LABELS, STATUS_LABELS
from src.routes import auth, tickets, users
from src.routes.common import csrf_token, current_user, verify_csrf
from src.utils.database import connect, init_schema
from src.utils.exceptions import HelpDeskError
from src.utils.logging_setup import get_logger, setup_logging

VERSION = "1.0.0"
LOGGER = get_logger("app")


def create_app(settings=None, config_overrides=None) -> Flask:
    settings = settings or load_settings()
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.secret_key = settings.secret_key
    app.config.update(
        MAX_CONTENT_LENGTH=settings.max_request_kb * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        CSRF_ENABLED=settings.csrf_enabled,
        TESTING=settings.testing,
        SETTINGS=settings,
    )
    if config_overrides:
        app.config.update(config_overrides)

    if not settings.testing:
        setup_logging(settings.log_dir, settings.log_level)

    with closing(connect(settings.database_path)) as connection:
        init_schema(connection)

    app.register_blueprint(auth.bp)
    app.register_blueprint(tickets.bp)
    app.register_blueprint(users.bp)

    @app.before_request
    def load_context():
        g.db = connect(settings.database_path)
        g.services = build_services(g.db, settings)
        g.user = None
        user_id = session.get("user_id")
        if user_id:
            started = session.get("login_at", 0)
            timeout = settings.session_timeout_minutes * 60
            if started and time.time() - started > timeout:
                session.clear()
            else:
                try:
                    user = g.services.auth.get_user(user_id)
                except HelpDeskError:
                    session.clear()
                else:
                    if user.is_active:
                        g.user = user
                        session["login_at"] = time.time()
                    else:
                        session.clear()
        verify_csrf()

    @app.teardown_appcontext
    def close_db(_error=None):
        connection = g.pop("db", None)
        if connection is not None:
            connection.close()

    @app.context_processor
    def inject_globals():
        return {
            "current_user": current_user(),
            "csrf_token": csrf_token,
            "status_labels": STATUS_LABELS,
            "priority_labels": PRIORITY_LABELS,
            "role_labels": ROLE_LABELS,
            "roles": list(Role),
            "app_version": VERSION,
        }

    @app.get("/")
    def index():
        if current_user() is None:
            return redirect(url_for("auth.login"))
        return redirect(url_for("tickets.list_tickets"))

    @app.errorhandler(HelpDeskError)
    def handle_domain_error(error):
        LOGGER.warning("%s %s: %s", request.method, request.path, error.message)
        return render_template(
            "error.html", code=error.status_code, message=error.message
        ), error.status_code

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        message = error.description or "Произошла ошибка"
        if error.code == 404:
            message = "Страница не найдена"
        return render_template(
            "error.html", code=error.code, message=message
        ), error.code

    @app.errorhandler(Exception)
    def handle_unexpected(error):
        LOGGER.exception("Необработанная ошибка: %s", error)
        return render_template(
            "error.html", code=500,
            message="Внутренняя ошибка приложения. Попробуйте позже."
        ), 500

    return app
