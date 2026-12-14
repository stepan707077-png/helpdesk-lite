"""Маршруты работы с заявками."""

from flask import (
    Blueprint, flash, redirect, render_template, request, url_for
)

from src.models.ticket import CATEGORIES, STATUS_LABELS, TicketStatus
from src.routes.common import (
    current_user, get_services, handle_action, login_required
)
from src.utils.exceptions import HelpDeskError, ValidationError

bp = Blueprint("tickets", __name__, url_prefix="/tickets")


@bp.get("")
@login_required
def list_tickets():
    user = current_user()
    status = request.args.get("status", "").strip()
    search = request.args.get("search", "").strip()
    try:
        tickets = get_services().tickets.list_tickets(user, status or None, search or None)
    except HelpDeskError as error:
        flash(error.message, "error")
        tickets = get_services().tickets.list_tickets(user)
        status = ""
    return render_template(
        "tickets.html",
        tickets=tickets,
        status_filter=status,
        search=search,
        statuses=list(TicketStatus),
        status_labels=STATUS_LABELS,
    )


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create_ticket():
    form = {"subject": "", "description": "", "category": CATEGORIES[0],
            "priority": "NORMAL"}
    if request.method == "POST":
        form = {
            "subject": request.form.get("subject", ""),
            "description": request.form.get("description", ""),
            "category": request.form.get("category", ""),
            "priority": request.form.get("priority", ""),
        }
        try:
            ticket = get_services().tickets.create_ticket(
                current_user(),
                form["subject"],
                form["description"],
                form["category"],
                form["priority"],
            )
            flash("Заявка создана", "success")
            return redirect(url_for("tickets.show_ticket", ticket_id=ticket.id))
        except HelpDeskError as error:
            flash(error.message, "error")
    return render_template(
        "ticket_new.html", form=form, categories=CATEGORIES,
        priorities=[("LOW", "Низкий"), ("NORMAL", "Обычный"), ("HIGH", "Высокий")],
    )


@bp.get("/<int:ticket_id>")
@login_required
def show_ticket(ticket_id: int):
    user = current_user()
    service = get_services().tickets
    try:
        ticket = service.get_ticket(user, ticket_id)
        comments = service.comments(user, ticket_id)
        history = service.history(user, ticket_id)
    except HelpDeskError as error:
        flash(error.message, "error")
        return redirect(url_for("tickets.list_tickets"))
    actions = service.available_actions(user, ticket)
    names = {ticket.author_id: service.user_name(ticket.author_id)}
    if ticket.assignee_id:
        names[ticket.assignee_id] = service.user_name(ticket.assignee_id)
    for comment in comments:
        names.setdefault(comment.author_id, service.user_name(comment.author_id))
    for entry in history:
        names.setdefault(entry.actor_id, service.user_name(entry.actor_id))
    staff = service.staff_list() if actions["can_assign"] else []
    return render_template(
        "ticket_detail.html", ticket=ticket, comments=comments, history=history,
        actions=actions, names=names, staff=staff,
        status_labels=STATUS_LABELS,
    )


def _ticket_action(ticket_id: int, message: str, call):
    try:
        call()
        flash(message, "success")
    except HelpDeskError as error:
        flash(error.message, "error")
    return redirect(url_for("tickets.show_ticket", ticket_id=ticket_id))


@bp.post("/<int:ticket_id>/comment")
@login_required
def add_comment(ticket_id: int):
    internal = request.form.get("internal") == "on"
    message = "Внутренняя заметка добавлена" if internal else "Комментарий добавлен"
    return _ticket_action(
        ticket_id, message,
        lambda: get_services().tickets.add_comment(
            current_user(), ticket_id, request.form.get("text", ""), internal
        ),
    )


@bp.post("/<int:ticket_id>/take")
@login_required
def take(ticket_id: int):
    return _ticket_action(
        ticket_id, "Заявка взята в работу",
        lambda: get_services().tickets.take(current_user(), ticket_id),
    )


@bp.post("/<int:ticket_id>/assign")
@login_required
def assign(ticket_id: int):
    raw = request.form.get("assignee_id", "")
    try:
        assignee_id = int(raw)
    except (TypeError, ValueError):
        flash("Выберите исполнителя", "error")
        return redirect(url_for("tickets.show_ticket", ticket_id=ticket_id))
    return _ticket_action(
        ticket_id, "Исполнитель назначен",
        lambda: get_services().tickets.assign(current_user(), ticket_id, assignee_id),
    )


@bp.post("/<int:ticket_id>/resolve")
@login_required
def resolve(ticket_id: int):
    return _ticket_action(
        ticket_id, "Заявка отмечена как решённая",
        lambda: get_services().tickets.resolve(current_user(), ticket_id),
    )


@bp.post("/<int:ticket_id>/confirm")
@login_required
def confirm(ticket_id: int):
    return _ticket_action(
        ticket_id, "Решение подтверждено, заявка закрыта",
        lambda: get_services().tickets.confirm(current_user(), ticket_id),
    )


@bp.post("/<int:ticket_id>/return")
@login_required
def return_to_work(ticket_id: int):
    return _ticket_action(
        ticket_id, "Заявка возвращена в работу",
        lambda: get_services().tickets.return_to_work(current_user(), ticket_id),
    )
