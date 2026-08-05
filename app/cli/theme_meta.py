
#* Theme catalogue. Visuals live in static/css/themes.css keyed by the same names.
#/ Каталог тем. Визуал лежит в static/css/themes.css с теми же именами.
THEMES = [
    ("kali", "Kali", "Современный тёмный терминал (по умолчанию)"),
    ("macos", "Apple Terminal", "Полупрозрачное тёмное окно терминала macOS"),
    ("green", "Green Phosphor", "Зелёный фосфор старого CRT-монитора"),
    ("amber", "Amber Phosphor", "Янтарный фосфор, как в терминале Fallout"),
    ("crt", "CRT TV", "Старый телевизор: рябь, выпуклое стекло, мерцание"),
    ("dos", "MS-DOS", "Классический DOS: чёрный фон, яркий текст"),
    ("matrix", "Matrix", "Зелёный дождь из кода"),
    ("retro", "Windows Retro", "Голубой фон старого окна Command Prompt"),
    ("hacker", "Hacker", "Неоновая зелень со свечением"),
    ("paper", "Paper Terminal", "Светлая тема, бумага и краска"),
    ("solarized", "Solarized", "Спокойная палитра Solarized Dark"),
    ("phantom", "Phantom", "Белый текст на глубоком чёрном, призрачный вайб"),
    ("vscode", "VS Code", "Тёмный редактор VS Code Dark+"),
    ("vim", "Vim", "Классический Vim: чёрный фон, зелёный акцент"),
    ("xcode", "Xcode", "Тёмный редактор Xcode (macOS)"),
    ("tokyonight", "Tokyo Night", "Неоновая ночная палитра TokyoNight"),
    ("dracula", "Dracula", "Знаменитая фиолетовая палитра Dracula"),
]

THEME_NAMES = {name for name, _, _ in THEMES}


def theme_exists(name: str) -> bool:
    return name in THEME_NAMES


def theme_desc(name: str) -> str:
    #* Description is translated with the language of the current request.
    #/ Описание переводится языком текущего запроса.
    from app.i18n import t

    for item in THEMES:
        if item[0] == name:
            return f"{item[1]} — {t(item[2])}"
    return name
