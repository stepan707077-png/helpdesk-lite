"""Сборка презентации защиты HelpDeskLite (15 слайдов, 16:9)."""

from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent
SHOTS = ROOT / "screenshots"
OUT = ROOT / "Project_Presentation.pptx"

PRIMARY = RGBColor(0x1F, 0x4E, 0x79)
ACCENT = RGBColor(0x2E, 0x75, 0xB6)
LIGHT = RGBColor(0xF2, 0xF2, 0xF2)
TEXT = RGBColor(0x33, 0x33, 0x33)
MUTED = RGBColor(0x6B, 0x7A, 0x8C)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREEN = RGBColor(0x1E, 0x7D, 0x4F)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def box(slide, left, top, width, height, text="", *, fill=None, line=None,
        size=18, bold=False, color=TEXT, align=PP_ALIGN.LEFT,
        anchor=MSO_ANCHOR.TOP, radius=True, font="Calibri", spacing=1.0):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, Inches(left), Inches(top),
                                   Inches(width), Inches(height))
    if fill is None:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(1)
    shape.shadow.inherit = False
    frame = shape.text_frame
    frame.word_wrap = True
    frame.margin_left = Inches(0.14)
    frame.margin_right = Inches(0.14)
    frame.margin_top = Inches(0.08)
    frame.margin_bottom = Inches(0.08)
    frame.vertical_anchor = anchor
    lines = text.split("\n") if text else []
    for index, line_text in enumerate(lines):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = align
        paragraph.line_spacing = spacing
        run = paragraph.add_run()
        run.text = line_text
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
        run.font.name = font
    return shape


def textbox(slide, left, top, width, height, text, *, size=18, bold=False,
            color=TEXT, align=PP_ALIGN.LEFT, font="Calibri", spacing=1.0):
    frame = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width),
                                     Inches(height)).text_frame
    frame.word_wrap = True
    frame.margin_left = 0
    frame.margin_right = 0
    frame.margin_top = 0
    frame.margin_bottom = 0
    for index, line_text in enumerate(text.split("\n")):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = align
        paragraph.line_spacing = spacing
        run = paragraph.add_run()
        run.text = line_text
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
        run.font.name = font
    return frame


def new_slide(number, title, subtitle=None):
    slide = prs.slides.add_slide(BLANK)
    box(slide, 0, 0, 13.333, 0.12, fill=PRIMARY, radius=False)
    textbox(slide, 0.75, 0.5, 11.8, 0.8, title, size=30, bold=True, color=PRIMARY)
    if subtitle:
        textbox(slide, 0.75, 1.22, 11.8, 0.45, subtitle, size=15, color=MUTED)
    footer = f"HelpDeskLite v1.0.0 | Защита проекта | слайд {number}"
    textbox(slide, 0.75, 7.05, 11.8, 0.3, footer, size=11, color=MUTED)
    return slide


def bullets(slide, items, *, left=0.8, top=1.6, width=6.2, size=19,
            gap=0.62, color=TEXT):
    for index, item in enumerate(items):
        y = top + index * gap
        box(slide, left, y + 0.11, 0.13, 0.13, fill=ACCENT)
        textbox(slide, left + 0.3, y, width, 0.55, item, size=size, color=color,
                spacing=1.05)


def picture_fit(slide, path, left, top, max_w, max_h, border=True):
    with Image.open(path) as image:
        width_px, height_px = image.size
    ratio = width_px / height_px
    width = max_w
    height = width / ratio
    if height > max_h:
        height = max_h
        width = height * ratio
    x = left + (max_w - width) / 2
    y = top + (max_h - height) / 2
    if border:
        box(slide, x - 0.04, y - 0.04, width + 0.08, height + 0.08,
            fill=WHITE, line=RGBColor(0xDC, 0xE3, 0xEA), radius=False)
    slide.shapes.add_picture(str(path), Inches(x), Inches(y),
                             Inches(width), Inches(height))
    return x, y, width, height


# --- 1. Титульный --------------------------------------------------------
slide = prs.slides.add_slide(BLANK)
box(slide, 0, 0, 13.333, 7.5, fill=PRIMARY, radius=False)
box(slide, 0.9, 1.15, 0.09, 2.4, fill=RGBColor(0x9F, 0xC6, 0xEA), radius=False)
textbox(slide, 1.25, 1.05, 10.5, 0.6, "УЧЕБНЫЙ ПРОЕКТ · ЗАЩИТА", size=14,
        bold=True, color=RGBColor(0x9F, 0xC6, 0xEA))
textbox(slide, 1.25, 1.6, 10.5, 1.3, "HelpDeskLite", size=54, bold=True,
        color=WHITE)
textbox(slide, 1.25, 2.9, 10.5, 0.9,
        "Информационная система обработки заявок\nслужбы технической поддержки",
        size=24, color=RGBColor(0xD6, 0xE8, 0xF7), spacing=1.15)
textbox(slide, 1.25, 4.35, 10.5, 0.4, "Версия v1.0.0", size=18,
        color=RGBColor(0x9F, 0xC6, 0xEA))
textbox(slide, 1.25, 5.55, 10.5, 0.9,
        "Автор: Литвинов Степан Юрьевич\nPython 3.14.5 · Flask 3.1.2 · SQLite · Jinja2",
        size=16, color=WHITE, spacing=1.3)
textbox(slide, 0.9, 6.85, 11.5, 0.3,
        "HelpDeskLite v1.0.0 | Защита проекта | слайд 1", size=11,
        color=RGBColor(0x9F, 0xC6, 0xEA))

# --- 2. Актуальность -----------------------------------------------------
slide = new_slide(2, "Актуальность",
                  "Обращения теряются, пока идут по разным каналам")
channels = [("Почта", 2.2), ("Мессенджеры", 3.6), ("Устные просьбы", 5.0)]
for name, y in channels:
    box(slide, 1.0, y, 2.7, 0.7, name, fill=LIGHT, line=RGBColor(0xDC, 0xE3, 0xEA),
        size=17, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
box(slide, 4.35, 3.1, 1.3, 1.2, "→", fill=None, size=40, color=ACCENT,
    align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
box(slide, 6.0, 2.55, 3.1, 2.3,
    "Единая очередь\nзаявок\n\nстатус · исполнитель\nистория · сроки",
    fill=ACCENT, size=18, color=WHITE, align=PP_ALIGN.CENTER,
    anchor=MSO_ANCHOR.MIDDLE)
textbox(slide, 9.5, 2.55, 3.1, 2.3,
        "До 30% обращений\nповторяются или\nтеряются без ответа",
        size=17, color=TEXT, spacing=1.25)
textbox(slide, 9.5, 5.0, 3.1, 0.5, "Проблема организационная,\nа не техническая",
        size=14, color=MUTED, spacing=1.2)

# --- 3. Проблема и решение ----------------------------------------------
slide = new_slide(3, "Проблема и решение",
                  "Простое локальное решение вместо дорогих коммерческих систем")
box(slide, 0.9, 1.75, 5.5, 4.6, fill=LIGHT, radius=True)
textbox(slide, 1.2, 1.95, 4.9, 0.5, "Было", size=22, bold=True,
        color=RGBColor(0xB3, 0x26, 0x1E))
bullets(slide, ["Заявки в почте и мессенджерах",
                "Нет единого статуса и исполнителя",
                "История теряется в переписке",
                "Сроки не контролируются",
                "Руководитель не видит нагрузку"],
        left=1.2, top=2.55, width=4.8, size=17, gap=0.62)
box(slide, 6.9, 1.75, 5.5, 4.6, fill=RGBColor(0xE7, 0xF6, 0xEE), radius=True)
textbox(slide, 7.2, 1.95, 4.9, 0.5, "Стало", size=22, bold=True, color=GREEN)
bullets(slide, ["Одна очередь обращений",
                "Четыре статуса заявки",
                "Каждое действие в истории",
                "Исполнитель и приоритет у каждой заявки",
                "Роли и разграничение доступа"],
        left=7.2, top=2.55, width=4.8, size=17, gap=0.62)
textbox(slide, 0.9, 6.5, 11.5, 0.4,
        "Коммерческие системы избыточны и платны — HelpDeskLite закрывает базовый процесс бесплатно и локально.",
        size=14, color=MUTED)

# --- 4. Цель и задачи ----------------------------------------------------
slide = new_slide(4, "Цель и задачи",
                  "Цель: полный цикл заявки без сторонних каналов")
goals = [
    ("1", "Проанализировать процесс обработки обращений"),
    ("2", "Спроектировать слоистую архитектуру и схему данных"),
    ("3", "Реализовать заявки, роли, комментарии и историю"),
    ("4", "Покрыть бизнес-логику автоматическими тестами"),
    ("5", "Подготовить документацию и выпустить версию v1.0.0"),
]
for index, (num, text) in enumerate(goals):
    y = 1.85 + index * 0.92
    box(slide, 0.95, y, 0.62, 0.62, num, fill=ACCENT, size=20, bold=True,
        color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    textbox(slide, 1.8, y + 0.08, 10.4, 0.5, text, size=19)
box(slide, 9.4, 1.85, 2.9, 2.6,
    "9 минут 35 секунд\nдоклад\n\n+2 минуты\nдемонстрация",
    fill=LIGHT, size=17, color=TEXT, align=PP_ALIGN.CENTER,
    anchor=MSO_ANCHOR.MIDDLE)

# --- 5. Целевая аудитория ------------------------------------------------
slide = new_slide(5, "Целевая аудитория", "Четыре роли — четыре набора задач")
cards = [
    ("Клиент", "Создаёт заявку,\nвидит только свои,\nподтверждает решение", 0.85),
    ("Специалист", "Берёт в работу,\nрешает, ведёт\nвнутренние заметки", 3.95),
    ("Администратор", "Управляет\nпользователями\nи ролями", 7.05),
    ("Гость", "Регистрируется\nи входит\nв систему", 10.15),
]
for title, body, x in cards:
    box(slide, x, 2.0, 2.85, 3.5, fill=WHITE, line=RGBColor(0xDC, 0xE3, 0xEA))
    box(slide, x, 2.0, 2.85, 0.12, fill=ACCENT, radius=False)
    textbox(slide, x + 0.2, 2.3, 2.45, 0.5, title, size=19, bold=True,
            color=PRIMARY)
    textbox(slide, x + 0.2, 2.95, 2.45, 1.9, body, size=15, color=TEXT,
            spacing=1.25)
textbox(slide, 0.85, 5.9, 11.5, 0.6,
        "Права проверяются на сервере: клиент не получает доступ к чужим заявкам даже по прямому адресу.",
        size=15, color=MUTED)

# --- 6. Функциональные возможности --------------------------------------
slide = new_slide(6, "Функциональные возможности",
                  "Восемь функций, реализованных и проверенных")
features = [
    "Регистрация и вход", "Три роли и права", "Создание заявки",
    "Очередь, поиск, фильтр", "Жизненный цикл заявки", "Назначение исполнителя",
    "Комментарии и история", "Управление пользователями",
]
for index, feature in enumerate(features):
    column = index % 2
    row = index // 2
    x = 0.85 + column * 3.25
    y = 1.85 + row * 1.05
    box(slide, x, y, 3.0, 0.78, feature, fill=LIGHT,
        line=RGBColor(0xDC, 0xE3, 0xEA), size=16, anchor=MSO_ANCHOR.MIDDLE)
picture_fit(slide, SHOTS / "06-new-ticket.jpeg", 7.3, 1.75, 5.2, 4.65)

# --- 7. Технологии -------------------------------------------------------
slide = new_slide(7, "Технологии", "Минимальный стек с низким порогом входа")
stack = [
    ("Python 3.14.5", "язык разработки"),
    ("Flask 3.1.2", "маршруты и шаблоны"),
    ("Jinja2 3.1.6", "серверный рендеринг"),
    ("SQLite", "хранение данных без сервера"),
    ("unittest + coverage", "109 тестов, покрытие ~80%"),
    ("Git", "версионирование и релиз"),
]
for index, (name, role) in enumerate(stack):
    y = 1.8 + index * 0.78
    box(slide, 0.9, y, 3.2, 0.62, name, fill=PRIMARY, size=17, bold=True,
        color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    textbox(slide, 4.35, y + 0.1, 5.5, 0.45, role, size=17, color=TEXT)
box(slide, 8.4, 1.8, 4.0, 4.68, fill=LIGHT)
textbox(slide, 8.65, 2.0, 3.5, 0.5, "Почему так", size=19, bold=True,
        color=PRIMARY)
textbox(slide, 8.65, 2.6, 3.5, 3.6,
        "• Один разработчик\n"
        "• Локальное развёртывание\n"
        "• Нет отдельного сервера БД\n"
        "• Тесты без внешних\n  зависимостей\n"
        "• Быстрый старт для проверки",
        size=15, color=TEXT, spacing=1.35)

# --- 8. Архитектура ------------------------------------------------------
slide = new_slide(8, "Архитектура", "Слоистая архитектура с односторонними зависимостями")
layers = [
    ("Маршруты Flask", "src/routes — приём запроса, вход, роли, рендеринг", 1.7),
    ("Сервисы", "src/services — бизнес-правила, валидация, права на объект", 2.75),
    ("Модели и репозитории", "src/models — SQL, строки → объекты", 3.8),
    ("SQLite", "users · tickets · comments · ticket_history", 4.85),
]
for name, detail, y in layers:
    box(slide, 1.0, y, 11.3, 0.82, fill=WHITE, line=ACCENT)
    textbox(slide, 1.25, y + 0.12, 3.6, 0.5, name, size=18, bold=True,
            color=PRIMARY)
    textbox(slide, 4.95, y + 0.16, 7.1, 0.5, detail, size=14, color=TEXT)
    if y < 4.8:
        textbox(slide, 6.3, y + 0.8, 0.6, 0.3, "▼", size=15, color=ACCENT,
                align=PP_ALIGN.CENTER)
textbox(slide, 1.0, 5.95, 11.3, 0.7,
        "Утилиты: validators, security, permissions, logging, database.\n"
        "Нижние слои не знают о Flask — логика тестируется без сервера.",
        size=14, color=MUTED, spacing=1.35)

# --- 9. Структура проекта ------------------------------------------------
slide = new_slide(9, "Структура проекта", "Код, тесты и документация хранятся вместе")
tree = (
    "helpdesk-lite/\n"
    "├── config/          app.example.ini\n"
    "├── docs/            руководства и отчёты\n"
    "├── presentation/    защита проекта\n"
    "├── scripts/         seed_demo.py\n"
    "├── src/\n"
    "│   ├── models/      модели и репозитории\n"
    "│   ├── services/    бизнес-логика\n"
    "│   ├── routes/      контроллеры\n"
    "│   ├── templates/   Jinja2\n"
    "│   ├── static/      style.css\n"
    "│   └── utils/       валидация, безопасность\n"
    "├── tests/           109 тестов\n"
    "├── requirements.txt\n"
    "└── README.md"
)
box(slide, 0.9, 1.7, 7.0, 5.0, fill=RGBColor(0x1E, 0x2A, 0x36), radius=False)
textbox(slide, 1.15, 1.9, 6.55, 4.6, tree, size=13.5, color=RGBColor(0xE6, 0xED, 0xF3),
        font="Consolas", spacing=1.12)
box(slide, 8.3, 1.7, 4.2, 2.2, fill=LIGHT)
textbox(slide, 8.55, 1.9, 3.7, 1.8,
        "34 файла исходного кода\n~10 800 строк\n\n109 тестов",
        size=18, color=TEXT, spacing=1.3)
box(slide, 8.3, 4.15, 4.2, 2.55, fill=LIGHT)
textbox(slide, 8.55, 4.35, 3.7, 2.2,
        "Документация:\n• руководство пользователя\n• инструкция по установке\n"
        "• устранение неисправностей\n• стандарты кодирования",
        size=14, color=TEXT, spacing=1.3)

# --- 10. Реализация функций ---------------------------------------------
slide = new_slide(10, "Реализация функций",
                  "Карточка заявки: статусы, комментарии, внутренние заметки, история")
picture_fit(slide, SHOTS / "10-ticket-admin.jpeg", 0.7, 1.65, 5.7, 3.9)
picture_fit(slide, SHOTS / "10-users.jpeg", 6.7, 1.65, 5.9, 3.9)
textbox(slide, 0.7, 5.75, 5.7, 1.1,
        "Карточка заявки: исполнитель, действия по статусу, комментарии и полная история изменений.",
        size=14, color=MUTED)
textbox(slide, 6.7, 5.75, 5.9, 1.1,
        "Управление пользователями: создание, смена роли, блокировка и защита последнего администратора.",
        size=14, color=MUTED)

# --- 11. Тестирование ----------------------------------------------------
slide = new_slide(11, "Тестирование", "109 автоматических тестов, покрытие около 80%")
stats = [("109", "тестов"), ("80%", "покрытия"), ("15", "ручных проверок"), ("0", "открытых дефектов")]
for index, (value, label) in enumerate(stats):
    x = 0.85 + index * 2.25
    box(slide, x, 1.8, 2.0, 1.55, fill=LIGHT)
    textbox(slide, x + 0.1, 1.95, 1.8, 0.7, value, size=30, bold=True,
            color=ACCENT, align=PP_ALIGN.CENTER)
    textbox(slide, x + 0.1, 2.7, 1.8, 0.4, label, size=13, color=MUTED,
            align=PP_ALIGN.CENTER)
tests = [
    ("test_user_service.py", 39), ("test_ticket_service.py", 38),
    ("test_integration.py", 17), ("test_regression.py", 8),
    ("test_comments.py", 5), ("test_logging.py", 2),
]
for index, (name, count) in enumerate(tests):
    y = 3.7 + index * 0.45
    textbox(slide, 0.9, y, 3.3, 0.4, name, size=13, color=TEXT, font="Consolas")
    width = count / 45 * 5.0
    box(slide, 4.3, y + 0.06, width, 0.26, fill=ACCENT, radius=False)
    textbox(slide, 4.35 + width, y, 0.8, 0.35, str(count), size=13, color=MUTED)
box(slide, 9.6, 3.65, 3.0, 2.6, fill=RGBColor(0xE7, 0xF6, 0xEE))
textbox(slide, 9.85, 3.9, 2.55, 2.1,
        "Регрессионные тесты\n\n8 дефектов закрыты\nи закреплены\nавтотестами",
        size=14, color=TEXT, spacing=1.35)

# --- 12. Демонстрация ----------------------------------------------------
slide = new_slide(12, "Демонстрация", "Три сценария в работающем приложении")
scenarios = [
    ("1", "Клиент", "Создаёт заявку «Не открывается почта», указывает категорию и приоритет", "0:40"),
    ("2", "Специалист", "Берёт заявку в работу, комментирует, оставляет внутреннюю заметку, решает", "0:50"),
    ("3", "Администратор", "Создаёт пользователя, меняет роль, блокирует учётную запись", "0:30"),
]
for index, (num, role, action, timing) in enumerate(scenarios):
    y = 1.8 + index * 1.35
    box(slide, 0.9, y, 0.7, 0.95, num, fill=ACCENT, size=22, bold=True,
        color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    box(slide, 1.75, y, 8.9, 0.95, fill=WHITE, line=RGBColor(0xDC, 0xE3, 0xEA))
    textbox(slide, 1.95, y + 0.1, 2.0, 0.4, role, size=16, bold=True, color=PRIMARY)
    textbox(slide, 1.95, y + 0.48, 8.4, 0.4, action, size=14, color=TEXT)
    textbox(slide, 10.85, y + 0.25, 1.5, 0.4, timing, size=15, color=MUTED)
box(slide, 0.9, 5.95, 11.5, 0.75,
    "Резервный вариант: скриншоты всех экранов и консольный сценарий python -m src.main demo",
    fill=LIGHT, size=15, color=TEXT, align=PP_ALIGN.CENTER,
    anchor=MSO_ANCHOR.MIDDLE)

# --- 13. Результаты ------------------------------------------------------
slide = new_slide(13, "Результаты", "Готовый продукт с измеримыми показателями")
results = [("v1.0.0", "версия"), ("8", "функций"), ("109", "тестов"), ("~80%", "покрытия")]
for index, (value, label) in enumerate(results):
    x = 0.85 + index * 3.05
    box(slide, x, 1.85, 2.75, 2.2, fill=PRIMARY)
    textbox(slide, x + 0.1, 2.15, 2.55, 0.9, value, size=40, bold=True,
            color=WHITE, align=PP_ALIGN.CENTER)
    textbox(slide, x + 0.1, 3.15, 2.55, 0.5, label, size=16,
            color=RGBColor(0xC6, 0xDD, 0xF1), align=PP_ALIGN.CENTER)
textbox(slide, 0.85, 4.45, 11.6, 0.5, "Что получилось:", size=19, bold=True,
        color=PRIMARY)
bullets(slide, ["Работающее приложение с полным циклом заявки",
                "Три роли и серверная проверка прав",
                "Документация: пользователь, установка, сбои, стандарты",
                "Релиз и материалы защиты в репозитории"],
        left=0.9, top=4.95, width=11.4, size=16, gap=0.45)

# --- 14. Перспективы -----------------------------------------------------
slide = new_slide(14, "Перспективы", "Дорожная карта развития")
roadmap = [
    ("Сейчас", "SQLite, локальный запуск, базовые роли", ACCENT),
    ("Ближайшее", "Вложения, e-mail-уведомления, отчёты по SLA", PRIMARY),
    ("Дальше", "PostgreSQL, REST API, Docker, 2FA", RGBColor(0x4A, 0x5A, 0x6A)),
]
for index, (stage, text, color) in enumerate(roadmap):
    y = 1.9 + index * 1.55
    box(slide, 0.9, y, 2.2, 0.75, stage, fill=color, size=17, bold=True,
        color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    box(slide, 3.3, y, 8.9, 0.75, text, fill=LIGHT, size=16, color=TEXT,
        anchor=MSO_ANCHOR.MIDDLE)
textbox(slide, 0.9, 6.35, 11.5, 0.4,
        "Каждый шаг сохраняет обратную совместимость схемы данных и покрытие тестами.",
        size=14, color=MUTED)

# --- 15. Заключение ------------------------------------------------------
slide = prs.slides.add_slide(BLANK)
box(slide, 0, 0, 13.333, 7.5, fill=PRIMARY, radius=False)
textbox(slide, 0.95, 1.15, 11.4, 0.5, "ЗАКЛЮЧЕНИЕ", size=14, bold=True,
        color=RGBColor(0x9F, 0xC6, 0xEA))
textbox(slide, 0.95, 1.7, 11.4, 1.0, "Цель достигнута", size=42, bold=True,
        color=WHITE)
textbox(slide, 0.95, 2.95, 10.8, 1.5,
        "HelpDeskLite принимает, обрабатывает и закрывает заявки\n"
        "без переписки в сторонних каналах.",
        size=22, color=RGBColor(0xD6, 0xE8, 0xF7), spacing=1.25)
box(slide, 0.95, 4.7, 0.08, 1.15, fill=RGBColor(0x9F, 0xC6, 0xEA), radius=False)
textbox(slide, 1.3, 4.65, 9.5, 1.3,
        "Спасибо за внимание.\nГотов ответить на вопросы комиссии.",
        size=20, color=WHITE, spacing=1.3)
textbox(slide, 0.95, 6.5, 11.4, 0.5,
        "Литвинов Степан Юрьевич · HelpDeskLite v1.0.0", size=14,
        color=RGBColor(0x9F, 0xC6, 0xEA))
textbox(slide, 0.95, 6.95, 11.4, 0.3,
        "HelpDeskLite v1.0.0 | Защита проекта | слайд 15", size=11,
        color=RGBColor(0x9F, 0xC6, 0xEA))

prs.save(OUT)
print(f"Сохранено: {OUT}")
print(f"Слайдов: {len(prs.slides)}")
