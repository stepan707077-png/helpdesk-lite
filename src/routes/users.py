"""Маршруты управления пользователями."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from src.models.user import ROLE_LABELS, Role
from src.routes.common import current_user, get_services, role_required
from src.utils.exceptions import HelpDeskError

bp = Blueprint("users", __name__, url_prefix="/users")


@bp.get("")
@role_required(Role.ADMINISTRATOR)
def list_users():
    users = get_services().users.list_users(current_user())
    return render_template("users.html", users=users, roles=list(Role),
                           role_labels=ROLE_LABELS)


def _run(message: str, call):
    try:
        call()
        flash(message, "success")
    except HelpDeskError as error:
        flash(error.message, "error")
    return redirect(url_for("users.list_users"))


@bp.post("/create")
@role_required(Role.ADMINISTRATOR)
def create_user():
    return _run(
        "Пользователь создан",
        lambda: get_services().users.create_user(
            current_user(),
            request.form.get("login", ""),
            request.form.get("name", ""),
            request.form.get("email", ""),
            request.form.get("password", ""),
            request.form.get("role", Role.CLIENT.value),
        ),
    )


@bp.post("/<int:user_id>/edit")
@role_required(Role.ADMINISTRATOR)
def edit_user(user_id: int):
    return _run(
        "Данные пользователя обновлены",
        lambda: get_services().users.update_profile(
            current_user(), user_id,
            request.form.get("name", ""), request.form.get("email", ""),
        ),
    )


@bp.post("/<int:user_id>/role")
@role_required(Role.ADMINISTRATOR)
def change_role(user_id: int):
    return _run(
        "Роль изменена",
        lambda: get_services().users.change_role(
            current_user(), user_id, request.form.get("role", "")
        ),
    )


@bp.post("/<int:user_id>/active")
@role_required(Role.ADMINISTRATOR)
def set_active(user_id: int):
    active = request.form.get("active") == "1"
    return _run(
        "Учётная запись разблокирована" if active else "Учётная запись заблокирована",
        lambda: get_services().users.set_active(current_user(), user_id, active),
    )
