"""Точка входа HelpDeskLite.

Команды (из корня проекта):
    python -m src.main                 запуск веб-приложения
    python -m src.main run --port 8000 запуск на другом порту
    python -m src.main create-admin    создание первого администратора
    python -m src.main demo            консольный демонстрационный сценарий
"""

import argparse
import getpass
import os
import signal
import sys
import threading
from contextlib import closing

from werkzeug.serving import make_server

from src.app import create_app
from src.config import SettingsError, load_settings
from src.container import build_services
from src.demo import run_demo
from src.utils.database import connect, init_schema
from src.utils.exceptions import HelpDeskError
from src.utils.logging_setup import get_logger, setup_logging

LOGGER = get_logger("main")


def run_server(settings, host=None, port=None) -> int:
    host = host or settings.host
    port = settings.port if port is None else port
    try:
        app = create_app(settings)
        server = make_server(host, port, app, threaded=True)
    except (OSError, SystemExit) as error:
        LOGGER.critical("Не удалось запустить приложение на %s:%s: %s", host, port, error)
        print(f"Не удалось занять адрес {host}:{port}. Порт уже используется.", file=sys.stderr)
        return 1

    def stop(_signum, _frame):
        LOGGER.info("Получен сигнал остановки, завершаю работу...")
        threading.Thread(target=server.shutdown, daemon=True).start()

    for name in ("SIGINT", "SIGTERM"):
        if hasattr(signal, name):
            try:
                signal.signal(getattr(signal, name), stop)
            except (ValueError, OSError):
                pass

    LOGGER.info("Приложение запущено: http://%s:%s (БД: %s)", host, port,
                settings.database_path)
    print(f"HelpDeskLite запущен: http://{host}:{port}")
    print("Для остановки нажмите Ctrl+C")
    try:
        server.serve_forever()
    finally:
        server.server_close()
        LOGGER.info("Приложение остановлено.")
    return 0


def create_admin(settings, args) -> int:
    password = (args.password or os.environ.get("HELPDESK_ADMIN_PASSWORD")
                or getpass.getpass("Пароль администратора: "))
    with closing(connect(settings.database_path)) as connection:
        init_schema(connection)
        try:
            admin = build_services(connection, settings).auth.bootstrap_admin(
                args.login, args.name, args.email, password
            )
        except HelpDeskError as error:
            print(f"Ошибка: {error.message}", file=sys.stderr)
            return 1
    print(f"Администратор «{admin.login}» создан.")
    return 0


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="helpdesk", description=__doc__,
                                     formatter_class=argparse.RawTextHelpFormatter)
    sub = parser.add_subparsers(dest="command")
    run = sub.add_parser("run", help="запустить веб-приложение")
    run.add_argument("--host")
    run.add_argument("--port", type=int)
    admin = sub.add_parser("create-admin", help="создать администратора")
    admin.add_argument("--login", default="admin")
    admin.add_argument("--name", default="Администратор")
    admin.add_argument("--email", default="admin@example.com")
    admin.add_argument("--password")
    sub.add_parser("demo", help="консольный демонстрационный сценарий")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    try:
        settings = load_settings()
        setup_logging(settings.log_dir, settings.log_level)
    except (SettingsError, ValueError, OSError) as error:
        print(f"Ошибка настроек: {error}", file=sys.stderr)
        return 2
    if args.command == "demo":
        return run_demo()
    if args.command == "create-admin":
        return create_admin(settings, args)
    return run_server(settings, getattr(args, "host", None), getattr(args, "port", None))


if __name__ == "__main__":
    sys.exit(main())
