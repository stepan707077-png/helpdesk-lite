# Инструкция по установке HelpDeskLite

Версия документа: 1.0. Соответствует HelpDeskLite v1.0.0.

## 1. Состав поставки

```
helpdesk-lite/
├── config/app.example.ini   пример настроек
├── docs/                    документация
├── presentation/            материалы защиты
├── scripts/                 демонстрационные данные
├── src/                     исходный код
├── tests/                   109 автоматических тестов
├── requirements.txt         зависимости
├── README.md
└── .gitignore
```

## 2. Системные требования

| Параметр | Значение |
|----------|----------|
| Операционная система | Windows 10/11, Ubuntu 22.04+, macOS 13+ |
| Python | 3.11 или новее (проверено на 3.14.5) |
| Оперативная память | от 512 МБ |
| Свободное место | от 100 МБ |
| Свободный порт | 5000 (или иной по выбору) |
| Браузер | Chrome, Firefox, Edge актуальной версии |

Проверка версии Python:

```bash
python --version
```

## 3. Установка на Windows

### 3.1. Получение проекта

```powershell
git clone https://github.com/stepan707077-png/helpdesk-lite.git
cd helpdesk-lite
```

Если Git не установлен, скачайте архив проекта и распакуйте его в папку `C:\HelpDeskLite`.

### 3.2. Виртуальное окружение

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Если PowerShell блокирует запуск скриптов:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### 3.3. Зависимости

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3.4. Настройки

```powershell
copy config\app.example.ini config\app.ini
```

Откройте `config/app.ini` и при необходимости измените путь к базе, порт и каталог журналов. Секретный ключ рекомендуется задавать переменной окружения:

```powershell
$env:HELPDESK_SECRET_KEY = "длинная-случайная-строка"
```

### 3.5. Первый администратор

```powershell
python -m src.main create-admin --login admin --name "Администратор" --email admin@example.com
```

Пароль запрашивается интерактивно и не отображается на экране.

### 3.6. Запуск

```powershell
python -m src.main
```

Приложение доступно по адресу http://127.0.0.1:5000.

## 4. Установка на Linux и macOS

```bash
git clone https://github.com/stepan707077-png/helpdesk-lite.git
cd helpdesk-lite
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
cp config/app.example.ini config/app.ini
export HELPDESK_SECRET_KEY="длинная-случайная-строка"
python -m src.main create-admin --login admin
python -m src.main
```

## 5. Проверка установки

1. Откройте http://127.0.0.1:5000 — должна открыться страница входа.
2. Войдите под администратором и убедитесь, что доступен раздел «Пользователи».
3. Создайте тестовую заявку и проверьте её появление в списке.
4. Запустите автотесты:

```bash
python -m unittest discover -s tests -t . -v
```

Ожидаемый результат: `Ran 109 tests ... OK`.

## 6. Демонстрационные данные

```bash
python -m scripts.seed_demo
```

Скрипт создаёт администратора `admin`, специалиста `spec` и клиента `client` с паролями из вывода команды, а также шесть заявок в разных статусах. Повторный запуск не дублирует данные: существующие логины пропускаются.

## 7. Настройка параметров

| Параметр | Секция | По умолчанию | Назначение |
|----------|--------|--------------|------------|
| `path` | database | helpdesk.sqlite3 | файл базы данных |
| `session_timeout_minutes` | security | 30 | тайм-аут сеанса |
| `secret_key` | security | — | ключ подписи сессий |
| `host` | server | 127.0.0.1 | адрес прослушивания |
| `port` | server | 5000 | порт |
| `max_request_kb` | server | 1024 | предел размера запроса |
| `level` | logging | INFO | уровень журналирования |
| `dir` | logging | logs | каталог журналов |
| `max_attachment_mb` | tickets | 5 | резерв под вложения |

Переменные окружения имеют приоритет над файлом: `HELPDESK_DB`, `HELPDESK_SECRET_KEY`, `HELPDESK_HOST`, `HELPDESK_PORT`, `HELPDESK_LOG_DIR`, `HELPDESK_LOG_LEVEL`.

## 8. Запуск на другом порту

```bash
python -m src.main run --port 8000 --host 0.0.0.0
```

Параметр `--host 0.0.0.0` открывает доступ из локальной сети. Не используйте его без необходимости.

## 9. Обновление

1. Остановите приложение (`Ctrl+C`).
2. Сделайте резервную копию файла базы `helpdesk.sqlite3`.
3. Получите новую версию кода (`git pull`).
4. Выполните `pip install -r requirements.txt`.
5. Запустите приложение: схема базы обновляется автоматически при старте.

## 10. Удаление

1. Остановите приложение.
2. Удалите папку проекта.
3. При необходимости удалите файл базы и каталог `logs`.

## 11. Типичные проблемы установки

| Симптом | Причина | Решение |
|---------|---------|---------|
| `python: command not found` | Python не установлен или не в PATH | Установите Python 3.11+ с включённой опцией Add to PATH |
| `ModuleNotFoundError: flask` | зависимости не установлены | Активируйте окружение и выполните `pip install -r requirements.txt` |
| `Address already in use` | порт 5000 занят | Запустите с `--port 8001` |
| `Permission denied` при активации | политика PowerShell | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| Пустая страница без стилей | не загружен `static/style.css` | Проверьте целостность папки `src/static` |
| `database is locked` | параллельная запись | Закройте лишние экземпляры приложения |

Подробнее — в документе [TROUBLESHOOTING.md](TROUBLESHOOTING.md).
