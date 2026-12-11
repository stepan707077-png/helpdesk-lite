"""Маршруты регистрации, входа и выхода."""

import time
from urllib.parse import urlparse

from flask import (
    Blueprint, flash, redirect, render_template, request, session, url_for
)

from src.models.user import Role
from src.routes.common import current_user, get_services
from src.utils.exceptions import HelpDeskError

bp = Blueprint("auth", __name__)


def _safe_next(target: str | None) -> str | None:
    if not target:
        return None
    parsed = urlparse(target)
    if parsed.scheme or parsed.netloc or not target.startswith("/"):
        return None
    if target.startswith("//"):
        return None
    return target


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user() is not None:
        return redirect(url_for("tickets.list_tickets"))
    form = {"login": "", "name": "", "email": ""}
    if request.method == "POST":
        form = {
            "login": request.form.get("login", ""),
            "name": request.form.get("name", ""),
            "email": request.form.get("email", ""),
        }
        try:
            get_services().auth.register(
                form["login"],
                form["name"],
                form["email"],
                request.form.get("password", ""),
            )
            flash("Регистрация завершена. Войдите в систему.", "success")
            return redirect(url_for("auth.login"))
        except HelpDeskError as error:
            flash(error.message, "error")
    return render_template("register.html", form=form)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user() is not None:
        return redirect(url_for("tickets.list_tickets"))
    next_url = _safe_next(request.args.get("next"))
    if request.method == "POST":
        login_value = request.form.get("login", "")
        try:
            user = get_services().auth.authenticate(
                login_value, request.form.get("password", "")
            )
        except HelpDeskError as error:
            flash(error.message, "error")
            return render_template("login.html", login_value=login_value)
        session.clear()
        session["user_id"] = user.id
        session["login_at"] = time.time()
        flash(f"Добро пожаловать, {user.name}!", "success")
        return redirect(next_url or url_for("tickets.list_tickets"))
    return render_template("login.html", login_value="")


@bp.post("/logout")
def logout():
    session.clear()
    flash("Вы вышли из системы", "success")
    return redirect(url_for("auth.login"))
