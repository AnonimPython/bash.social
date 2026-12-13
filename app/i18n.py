

#* Minimal translation layer. Russian strings are the source, English the target.
#* Exact strings are translated by direct lookup; interpolated strings are matched
#* by turning their {placeholders} into capture groups, so code f-strings stay as-is.
#/ Минимальный слой перевода. Исходный язык — русский, целевой — английский.
#/ Точные строки переводятся прямым поиском; строки с подстановками сопоставляются
#/ через {плейсхолдеры}, поэтому f-строки в коде менять не нужно.

import re
from contextlib import contextmanager
from contextvars import ContextVar

from app.config import settings

#* Language used for the current request. Falls back to BS_DEFAULT_LANG.
#/ Язык текущего запроса. По умолчанию — BS_DEFAULT_LANG.
_CURRENT_LANG: ContextVar[str] = ContextVar("bs_lang", default="ru")


def default_lang() -> str:
    return settings.default_lang or "ru"


def get_lang() -> str:
    return _CURRENT_LANG.get() or default_lang()


def set_lang(lang: str | None):
    #* Returns the ContextVar token so the caller can reset_lang() later.
    #/ Возвращает токен ContextVar, чтобы позже можно было reset_lang().
    return _CURRENT_LANG.set(lang or default_lang())


def reset_lang(token) -> None:
    _CURRENT_LANG.reset(token)


@contextmanager
def use_lang(lang: str | None):
    token = _CURRENT_LANG.set(lang or default_lang())
    try:
        yield
    finally:
        _CURRENT_LANG.reset(token)


#* Exact string translations (Russian key -> English value).
#/ Переводы точных строк (русский ключ -> английское значение).
_EN = {
    # Guest / system.
    "Сначала войди в систему: /login <ник>": "Log in first: /login <nick>",
    "Слишком много команд. Подожди секунду.": "Too many commands. Wait a second.",
    "Слишком много сообщений. Подожди минуту.": "Too many messages. Wait a minute.",
    "Набери /help — полный список команд.": "Type /help for the full command list.",
    "Нет действия для подтверждения.": "Nothing to confirm.",
    "Например: /delete_account": "For example: /delete_account",
    "Удаление отменено.": "Deletion cancelled.",
    "Аккаунт удалён навсегда. До свидания!": "Account deleted forever. Goodbye!",
    "Если захочешь вернуться — создай новый: /register <ник> <пароль>": "Want to come back? Create a new one: /register <nick> <password>",
    "Блокировка отменена.": "Block cancelled.",
    "Пользователь не найден.": "User not found.",
    "Внутренняя ошибка терминала. Попробуй ещё раз.": "Terminal internal error. Try again.",
    "Сообщение слишком большое.": "Message too large.",
    "Некорректный JSON.": "Invalid JSON.",
    "Некорректный формат сообщения.": "Invalid message format.",
    "Неизвестный тип сообщения.": "Unknown message type.",
    "Не хватает аргументов.": "Not enough arguments.",
    "Регистрация временно отключена.": "Registration is temporarily disabled.",

    # /help group names.
    "АККАУНТ": "ACCOUNT",
    "ПОИСК И ДРУЗЬЯ": "SEARCH & FRIENDS",
    "СООБЩЕНИЯ": "MESSAGES",
    "ГРУППЫ": "GROUPS",
    "БЕЗОПАСНОСТЬ": "SECURITY",
    "НАСТРОЙКИ И ТЕМА": "SETTINGS & THEME",
    "СИСТЕМА": "SYSTEM",

    # Usage strings (registry).
    "/register <ник> <пароль>": "/register <nick> <password>",
    "/login <ник>": "/login <nick>",
    "/password <пароль>": "/password <password>",
    "/whois <ник>": "/whois <nick>",
    "/adduser <ник>": "/adduser <nick>",
    "/accept <ник>": "/accept <nick>",
    "/reject <ник>": "/reject <nick>",
    "/deluser <ник>": "/deluser <nick>",
    "/find <часть ника> [страница]": "/find <nick part> [page]",
    "/ls <раздел> [страница]": "/ls <section> [page]",
    "/contact <ник>": "/contact <nick>",
    "/msg <текст>": "/msg <text>",
    "/mk_group <название>": "/mk_group <name>",
    "/group <подкоманда>": "/group <subcommand>",
    "/block [<ник>]": "/block [<nick>]",
    "/unblock [<ник>]": "/unblock [<nick>]",
    "/settings [set <ключ> <значение> | security]": "/settings [set <key> <value> | security]",
    "/theme [имя]": "/theme [name]",
    "/language [язык]": "/language [language]",
    "/help [команда]": "/help [command]",
    "/history [количество]": "/history [count]",
    "/table <заголовки> ; <строка> ; ...": "/table <headers> ; <row> ; ...",

    # Help strings (registry).
    "Создаёт аккаунт и сразу входит в систему.": "Creates an account and logs you in right away.",
    "Начинает вход. Дальше система запросит пароль (/password).": "Starts login. The system then asks for the password (/password).",
    "Вводит пароль после /login. Пароль не показывается в истории команд.": "Enters the password after /login. Never shown in command history.",
    "Завершает сессию. Внутри чата недоступно — сначала /leave.": "Ends the session. Not available inside a chat — /leave first.",
    "Показывает информацию о твоём аккаунте.": "Shows info about your account.",
    "Публичная информация о другом пользователе.": "Public info about another user.",
    "Отправляет заявку в друзья. Друзьями станете после её принятия.": "Sends a friend request; you become friends once it is accepted.",
    "Принимает заявку в друзья: /accept <ник>.": "Accepts an incoming friend request: /accept <nick>.",
    "Отклоняет входящую заявку в друзья: /reject <ник>.": "Declines an incoming friend request: /reject <nick>.",
    "Показывает входящие и исходящие заявки в друзья.": "Shows incoming and outgoing friend requests.",
    "Удаляет пользователя из списка друзей.": "Removes a user from your friend list.",
    "Ищет пользователей по части ника без точного совпадения.": "Searches users by a nick fragment without an exact match.",
    "Универсальный список: /ls user · my_users · groups · unread.": "Universal list: /ls user · my_users · groups · unread.",
    "Открывает личный чат с пользователем и показывает историю.": "Opens a private chat with a user and shows the history.",
    "Отправляет сообщение в текущий чат. Можно просто писать текст без /msg.": "Sends a message in the current chat. Plain text without /msg also works.",
    "Выходит из текущего чата — личного или группового.": "Leaves the current chat — private or group.",
    "Удаляет все сообщения текущего чата. Сам чат остаётся открытым.": "Deletes all messages of the current chat; the chat itself stays open.",
    "Создаёт группу и сразу открывает её чат.": "Creates a group and opens its chat right away.",
    "Управление группами: create · join · invite · leave · kick · rename · members.": "Group management: create · join · invite · leave · kick · rename · members.",
    "Удаляет аккаунт навсегда (с подтверждением /y или /n).": "Permanently deletes the account (confirm with /y or /n).",
    "Блокирует пользователя (подтверждение /y). Можно из чата с ним.": "Blocks a user (confirmation /y). Can be done from a chat.",
    "Разблокирует пользователя. Можно из чата с ним.": "Unblocks a user. Can be done from a chat.",
    "Состояние безопасности аккаунта: шифрование, сессии, язык.": "Account security state: encryption, sessions, language.",
    "Настройки аккаунта. /settings set allow_messages friends · /settings security.": "Account settings. /settings set allow_messages friends · /settings security.",
    "Просмотр и смена темы терминала. /theme help · /theme ls — список всех тем.": "View and switch the terminal theme. /theme help · /theme ls — list of all themes.",
    "Меняет язык интерфейса. Без аргумента показывает список языков.": "Changes the interface language. Without an argument lists languages.",
    "Список всех команд или справка по конкретной команде.": "Lists all commands or help for one command.",
    "Очищает экран терминала.": "Clears the terminal screen.",
    "Показывает последние введённые команды (до 20).": "Shows the last entered commands (up to 20).",
    "Отправляет таблицу в текущий чат. Ячейки через |, строки через ;. Ссылка в ячейке: [link:https://...]": "Sends a table to the current chat. Cells use |, rows use ;. A link cell: [link:https://...]",
    "ТАБЛИЦА": "TABLE",
    "Первая строка — заголовок. Строки через ; , ячейки через |.": "The first row is the header. Rows use ; , cells use |.",
    "Пример:": "Example:",
    "Ссылка в ячейке: /table Сайт ; [link:https://example.com]": "Link in a cell: /table Site ; [link:https://example.com]",
    "Нужен заголовок и хотя бы одна строка.": "A header row and at least one row are required.",
    "Некорректная ссылка. Формат: [link:https://...]": "Invalid link. Format: [link:https://...]",
    "Таблица слишком большая.": "Table is too large.",

    # Auth.
    "Сначала выйди из чата: /leave": "Leave the chat first: /leave",
    "bash.social — РЕГИСТРАЦИЯ": "bash.social — REGISTRATION",
    "Аккаунт создан. Ты автоматически вошёл в систему.": "Account created. You are logged in automatically.",
    "Совет: набери /help, чтобы увидеть список команд.": "Tip: type /help to see the command list.",
    "Вход запущен.": "Login started.",
    "Введи пароль: /password <пароль>": "Enter the password: /password <password>",
    "Ты уже вошёл в систему.": "You are already logged in.",
    "Нельзя выйти из аккаунта прямо в чате. Сначала /leave": "Can't log out while inside a chat. /leave first",
    "нет": "none",
    "ПРОФИЛЬ": "PROFILE",
    "  ник: ": "  nick: ",
    "  статус: ": "  status: ",
    "  тема: ": "  theme: ",
    "  друзей: ": "  friends: ",
    "  непрочитанных: ": "  unread: ",
    "  активный чат: ": "  active chat: ",
    "  политика сообщений: ": "  message policy: ",
    "  приглашения в группы: ": "  group invites: ",
    "  Настройки: /settings · Тема: /theme": "  Settings: /settings · Theme: /theme",
    "Проверь ник: /find <часть ника>": "Check the nick: /find <nick part>",
    "  в сети с: ": "  online since: ",
    "  друг": "  friend",

    # Friends.
    "Как только он(а) примет заявку, вы станете друзьями.": "Once accepted, you will become friends.",
    "Статус заявок: /requests": "Request status: /requests",
    "ЗАЯВКИ В ДРУЗЬЯ": "FRIEND REQUESTS",
    "  Входящие — принять или отклонить:": "  Incoming — accept or decline:",
    "  Входящих заявок нет.": "  No incoming requests.",
    "  Ожидают ответа:": "  Waiting for a reply:",
    "  ещё не ответил(а)": "  hasn't replied yet",
    "  Исходящих заявок нет.": "  No outgoing requests.",
    "  Добавить в друзья: /adduser <ник>": "  Add friends: /adduser <nick>",
    "Введи минимум 2 символа для поиска.": "Enter at least 2 characters to search.",
    "  Никого не нашли. Попробуй другой фрагмент.": "  Nobody found. Try another fragment.",
    "друг": "friend",
    "Укажи раздел.": "Specify a section.",
    "Разделы: user · my_users · groups · unread": "Sections: user · my_users · groups · unread",
    "  Пусто.": "  Empty.",
    "  Пусто. Добавь друзей: /adduser <ник>": "  Empty. Add friends: /adduser <nick>",
    "  Пусто. Создай: /mk_group <название>": "  Empty. Create one: /mk_group <name>",
    "онлайн": "online",
    "офлайн": "offline",
    "  Войти: /group <код> · участники: /group members": "  Enter: /group <code> · members: /group members",
    "НЕПРОЧИТАННОЕ": "UNREAD",
    "  Непрочитанных сообщений нет.": "  No unread messages.",
    "  Открыть: /contact <ник> · /group <код>": "  Open: /contact <nick> · /group <code>",

    # Groups.
    "Список подкоманд: /group help": "Subcommands: /group help",
    "КОМАНДЫ /group": "/group COMMANDS",
    "  /group create <название>   — создать группу": "  /group create <name>      — create a group",
    "  /group join <код>          — вступить по коду-приглашению": "  /group join <code>        — join by invite code",
    "  /group invite <ник>        — пригласить друга (только создатель)": "  /group invite <nick>      — invite a friend (creator only)",
    "  /group members             — участники текущей группы": "  /group members            — members of the current group",
    "  /group kick <ник>          — исключить (создатель/админ)": "  /group kick <nick>        — kick out (creator/admin)",
    "  /group rename <название>   — переименовать (только создатель)": "  /group rename <name>      — rename (creator only)",
    "  /group leave               — выйти из текущей группы": "  /group leave              — leave the current group",
    "  /group delete              — удалить группу с перепиской (создатель)": "  /group delete             — delete the group with history (creator)",
    "  /group <код>               — открыть группу": "  /group <code>             — open a group",
    "  Создать коротко: /mk_group <название>": "  Quick create: /mk_group <name>",
    "ГРУППА СОЗДАНА": "GROUP CREATED",
    "Ты внутри группы — пиши сообщения сразу.": "You are inside the group — start typing messages.",
    "Вступить по коду: /group join <код> · Пригласить: /group invite <ник> · Выйти: /leave": "Join by code: /group join <code> · Invite: /group invite <nick> · Leave: /leave",
    "Ты не участник этой группы.": "You are not a member of this group.",
    "Сначала войди в группу: /group <код>": "Enter the group first: /group <code>",
    "Группа не найдена.": "Group not found.",
    "Ты не в группе.": "You are not in a group.",
    "  Исключить: /group kick <ник> · Пригласить: /group invite <ник>": "  Kick: /group kick <nick> · Invite: /group invite <nick>",

    # Chat.
    "Ты не в чате.": "You are not in a chat.",
    "Открой личку: /contact <ник> · Группы: /group help": "Open a DM: /contact <nick> · Groups: /group help",
    "Пустое сообщение.": "Empty message.",
    "Собеседник не найден.": "Contact not found.",
    "Нельзя открыть чат с самим собой.": "You can't open a chat with yourself.",
    "Писать: /msg <текст> или просто текст · Выйти: /leave": "Write: /msg <text> or just text · Leave: /leave",
    "Ты не находишься в чате.": "You are not in a chat.",
    "Непонятный тип чата.": "Unknown chat type.",
    "Чат пуст, но можно продолжать переписываться — просто вводи текст.": "The chat is empty, but you can keep messaging — just type text.",

    # Blocks.
    "Он(а) не сможет писать тебе личные сообщения.": "They won't be able to send you private messages.",
    "Подтверди: /y — заблокировать · /n — отмена": "Confirm: /y — block · /n — cancel",
    "Он(а) снова может писать тебе личные сообщения.": "They can send you private messages again.",

    # Account.
    "ВНИМАНИЕ! Удаление аккаунта нельзя отменить.": "WARNING! Account deletion cannot be undone.",
    "Все сообщения, друзья и группы будут удалены навсегда.": "All messages, friends and groups will be deleted forever.",
    "Подтверди: /y — удалить аккаунт · /n — отмена": "Confirm: /y — delete account · /n — cancel",
    "  шифрование сообщений: ": "  message encryption: ",
    "включено": "enabled",
    "  пароль: ": "  password: ",
    "  активных сессий: ": "  active sessions: ",
    "  язык интерфейса: ": "  interface language: ",
    "  Удалить аккаунт: /delete_account": "  Delete account: /delete_account",
    "ЯЗЫК / LANGUAGE": "LANGUAGE",
    "  Доступные языки / available:": "  Available languages:",
    "  Пример: /language Русский · /language English": "  Example: /language Russian · /language English",
    "Такого языка нет / No such language. Доступны: Русский · English.": "No such language. Available: Russian · English.",
    "/language — список языков · /settings — все настройки": "/language — language list · /settings — all settings",
    "Русский": "Russian",

    # Settings.
    "Подкоманды: set · security · help": "Subcommands: set · security · help",
    "НАСТРОЙКИ": "SETTINGS",
    "   # кто может писать тебе: everyone | friends | nobody": "   # who can message you: everyone | friends | nobody",
    "   # можно ли приглашать тебя в группы: on | off": "   # whether you can be invited to groups: on | off",
    "   # язык интерфейса: ru | en": "   # interface language: ru | en",
    "   # живые уведомления о сообщениях: on | off": "   # live message notifications: on | off",
    "  Изменить: /settings set <ключ> <значение>": "  Change: /settings set <key> <value>",
    "  Безопасность: /settings security · Язык: /language": "  Security: /settings security · Language: /language",
    "НАСТРОЙКИ — СПРАВКА": "SETTINGS — HELP",
    "  notifications   — on | off (живые уведомления о сообщениях)": "  notifications   — on | off (live message notifications)",
    "  Пример: /settings set allow_invites off": "  Example: /settings set allow_invites off",
    "  Состояние безопасности: /settings security": "  Security state: /settings security",

    # System.
    "ДОСТУПНЫЕ КОМАНДЫ": "AVAILABLE COMMANDS",
    "У каждой команды есть подсказка: /команда help": "Every command has a hint: /command help",
    "Приглашение меняется вместе с темой: /theme help": "The prompt changes with the theme: /theme help",
    "  История пуста.": "  History is empty.",

    # Themes.
    "Текущая тема: ": "Current theme: ",
    "Список тем: /theme help · Сменить: /theme <имя>": "List: /theme help · Change: /theme <name>",
    "Сменить: /theme <имя>": "Change: /theme <name>",
    "Список тем: /theme help": "Theme list: /theme help",
    "Тема обновлена: ": "Theme updated: ",
    "Современный тёмный терминал (по умолчанию)": "Modern dark terminal (default)",
    "Полупрозрачное тёмное окно терминала macOS": "Translucent dark macOS terminal window",
    "Зелёный фосфор старого CRT-монитора": "Green phosphor of an old CRT monitor",
    "Янтарный фосфор, как в терминале Fallout": "Amber phosphor, like in a Fallout terminal",
    "Старый телевизор: рябь, выпуклое стекло, мерцание": "Old TV: static, curved glass, flicker",
    "Классический DOS: чёрный фон, яркий текст": "Classic DOS: black background, bright text",
    "Зелёный дождь из кода": "Green rain of code",
    "Голубой фон старого окна Command Prompt": "Blue background of an old Command Prompt window",
    "Неоновая зелень со свечением": "Neon green with a glow",
    "Светлая тема, бумага и краска": "Light theme, paper and ink",
    "Спокойная палитра Solarized Dark": "Calm Solarized Dark palette",
    "Белый текст на глубоком чёрном, призрачный вайб": "White text on deep black, ghostly vibe",
    "Тёмный редактор VS Code Dark+": "Dark VS Code Dark+ editor",
    "Классический Vim: чёрный фон, зелёный акцент": "Classic Vim: black background, green accent",
    "Тёмный редактор Xcode (macOS)": "Dark Xcode (macOS) editor",
    "Неоновая ночная палитра TokyoNight": "Neon night TokyoNight palette",
    "Знаменитая фиолетовая палитра Dracula": "Famous purple Dracula palette",

    # Services.
    "Слишком много регистраций с этого адреса. Подожди немного.": "Too many registrations from this address. Wait a bit.",
    "Слишком много попыток входа. Подожди минуту.": "Too many login attempts. Wait a minute.",
    "Слишком много неудачных попыток. Подожди 5 минут.": "Too many failed attempts. Wait 5 minutes.",
    "Нет ожидающего входа. Сначала: /login <ник>": "No pending login. First: /login <nick>",
    "Неверный пароль. Попробуй ещё раз.": "Wrong password. Try again.",
    "Пароль не должен содержать ник.": "The password must not contain the nick.",
    "Придумай более надёжный пароль.": "Choose a stronger password.",
    "Нельзя применить это к самому себе.": "You can't apply this to yourself.",
    "Нельзя отправить заявку самому себе.": "You can't send a request to yourself.",
    "Нельзя принять собственную заявку.": "You can't accept your own request.",
    "Ты уже участник этой группы.": "You are already a member of this group.",
    "Приглашать в группу может только её создатель.": "Only the group creator can invite.",
    "Нельзя пригласить самого себя.": "You can't invite yourself.",
    "Удалить группу может только её создатель.": "Only the group creator can delete the group.",
    "Только создатель или администратор может исключать участников.": "Only the creator or an admin can kick members.",
    "Нельзя исключить создателя группы.": "You can't kick the group creator.",
    "Чтобы выйти из группы, используй /group leave": "To leave the group, use /group leave",
    "Переименовать группу может только её создатель.": "Only the group creator can rename the group.",
    "Не удалось сгенерировать код группы. Попробуй ещё раз.": "Couldn't generate a group code. Try again.",
    "Значение allow_messages: everyone | friends | nobody.": "allow_messages value: everyone | friends | nobody.",
    "Значение allow_invites: on | off.": "allow_invites value: on | off.",
    "Значение lang: ru | en.": "lang value: ru | en.",
    "Значение notifications: on | off.": "notifications value: on | off.",
    "Список настроек: /settings help": "Settings list: /settings help",
    "Некорректный ник.": "Invalid nick.",
}

#* Interpolated templates: Russian key with {placeholders} -> English template.
#/ Шаблоны с подстановками: русский ключ с {плейсхолдерами} -> английский шаблон.
_TPL = {
    "Ты уже вошёл как {ctx.user.nick}. Используй /logout": "Already logged in as {nick}. Use /logout",
    "Добро пожаловать, {user.nick}!": "Welcome, {nick}!",
    "Пользователь: {nick}": "User: {nick}",
    "Вход выполнен. Добро пожаловать, {user.nick}!": "Logged in. Welcome, {nick}!",
    "Сессия завершена. До встречи, {nick}!": "Session ended. See you, {nick}!",
    "Пользователь «{nick}» не найден.": "User «{nick}» not found.",
    "Пользователь «{raw_nick}» не найден.": "User «{nick}» not found.",
    "ПОЛЬЗОВАТЕЛЬ {target.nick}": "USER {nick}",
    "  Написать: /contact {target.nick} · Добавить: /adduser {target.nick}": "  Write: /contact {nick} · Add: /adduser {nick}",
    "Команда /{name} не найдена.": "Command /{name} not found.",
    "Команда /{args[0]} не найдена.": "Command /{args[0]} not found.",
    "Неизвестное действие «{pending.get('action')}».": "Unknown action «{action}».",
    "«{target.nick}» заблокирован(а).": "«{nick}» blocked.",
    "Он(а) не сможет писать тебе. Разблокировать: /unblock {target.nick}": "They won't be able to message you. Unblock: /unblock {nick}",
    "Заявка в друзья отправлена «{target.nick}».": "Friend request sent to «{nick}».",
    "Заявка принята. «{requester.nick}» теперь твой друг.": "Request accepted. «{nick}» is now your friend.",
    "Начать чат: /contact {requester.nick}": "Start a chat: /contact {nick}",
    "Заявка от «{requester.nick}» отклонена.": "Request from «{nick}» declined.",
    "«{target.nick}» удалён из списка друзей.": "«{nick}» removed from your friend list.",
    "ПОИСК «{term}» · найдено {total}": "SEARCH «{term}» · found {total}",
    "  Страница {page} из {pages} · далее: /find {term} {page + 1}": "  Page {page} of {pages} · next: /find {term} {page + 1}",
    "  Страница {page} из {pages} · далее: /ls user {page + 1}": "  Page {page} of {pages} · next: /ls user {page + 1}",
    "  Страница {page} из {pages} · открыть: /contact <ник>": "  Page {page} of {pages} · open: /contact <nick>",
    "Неизвестный раздел «{section}».": "Unknown section «{section}».",
    "ПОЛЬЗОВАТЕЛИ · всего {total}": "USERS · total {total}",
    "МОИ ДРУЗЬЯ · всего {total}": "MY FRIENDS · total {total}",
    "  ({n} нов.)": "  ({n} new)",
    "МОИ ГРУППЫ · всего {len(items)}": "MY GROUPS · total {count}",
    "роль: {role}": "role: {role}",
    "членов: {members}": "members: {members}",
    "{unread} нов.": "{unread} new",
    " — {count} новых": " — {count} new",
    "Неизвестная подкоманда /group {sub}": "Unknown /group subcommand {sub}",
    "ТЕМЫ · всего {len(THEMES)}": "THEMES · total {count}",
    "Тема обновлена: {desc}": "Theme updated: {desc}",
    "«{group.name}» создана.": "«{name}» created.",
    "  Код группы: {group.slug}": "  Group code: {slug}",
    "Группа с кодом «{slug}» не найдена.": "Group with code «{slug}» not found.",
    "Вступить: /group join {slug}": "Join: /group join {slug}",
    "--- {group.name} · группа [{group.slug}] · участников {member_count} · в чате {len(history)} сообщений ---": "--- {name} · group [{slug}] · members {member_count} · {count} messages in chat ---",
    "«{target.nick}» приглашён в группу «{group.name}».": "«{nick}» invited to group «{name}».",
    "Ты вышел из группы «{name}».": "You left the group «{name}».",
    "Группа «{name}» удалена вместе со всей перепиской.": "Group «{name}» deleted with all its history.",
    "«{target.nick}» исключён из группы «{group.name}».": "«{nick}» kicked from group «{name}».",
    "Группа переименована: «{name}».": "Group renamed: «{name}».",
    "УЧАСТНИКИ ГРУППЫ «{group.name}»": "GROUP MEMBERS «{name}»",
    "«{target.nick}» уже в твоём чёрном списке.": "«{nick}» is already in your blacklist.",
    "Заблокировать «{target.nick}»?": "Block «{nick}»?",
    "«{target.nick}» разблокирован(а).": "«{nick}» unblocked.",
    "«{target.nick}» запретил личные сообщения.": "«{nick}» has disabled private messages.",
    "«{receiver.nick}» запретил личные сообщения.": "«{nick}» has disabled private messages.",
    "«{target.nick}» заблокировал(а) тебя.": "«{nick}» has blocked you.",
    "«{receiver.nick}» заблокировал(а) тебя, поэтому писать ему(ей) нельзя.": "«{nick}» has blocked you, so you can't write to them.",
    "Ты заблокировал(а) «{target.nick}».": "You have blocked «{nick}».",
    "Ты заблокировал(а) «{receiver.nick}».": "You have blocked «{nick}».",
    "Разблокировать: /unblock {target.nick}": "Unblock: /unblock {nick}",
    "Разблокировать: /unblock {receiver.nick}": "Unblock: /unblock {nick}",
    "«{target.nick}» разрешает переписку только друзьям.": "«{nick}» allows messaging to friends only.",
    "«{receiver.nick}» разрешает переписку только друзьям.": "«{nick}» allows messaging to friends only.",
    "Добавь его: /adduser {target.nick}": "Add them: /adduser {nick}",
    "Добавь его: /adduser {receiver.nick}": "Add them: /adduser {nick}",
    "--- {target.nick} · переписка ({len(history)}) ---": "--- {nick} · chat ({count}) ---",
    "Ты вышел из чата «{name}».": "You left the chat «{name}».",
    "История чата очищена: удалено сообщений — {count}.": "Chat history cleared: {count} messages deleted.",
    "  Текущий / current: {_LANG_NAMES.get(current, current)}": "  Current: {name}",
    "Язык интерфейса: {name} · UI language: {other}": "Interface language: {name} · UI language: {other}",
    "Настройка обновлена: {updated}": "Setting updated: {updated}",
    "Неизвестная подкоманда /settings {sub}": "Unknown /settings subcommand {sub}",
    "ИСТОРИЯ КОМАНД · {len(items)}": "COMMAND HISTORY · {count}",
    "Темы «{name}» нет.": "Theme «{name}» doesn't exist.",
    "Ник «{nick}» уже занят. Придумай другой.": "Nick «{nick}» is taken. Choose another.",
    "«{target.nick}» нет в твоём чёрном списке.": "«{nick}» is not in your blacklist.",
    "«{target.nick}» уже у тебя в списке друзей.": "«{nick}» is already in your friend list.",
    "Ты уже отправил(а) заявку «{target.nick}». Ждём ответа.": "You already sent «{nick}» a request. Waiting for a reply.",
    "У тебя уже есть заявка от «{target.nick}».": "You already have a request from «{nick}».",
    "Принять: /accept {target.nick} · Отклонить: /reject {target.nick}": "Accept: /accept {nick} · Decline: /reject {nick}",
    "Нет входящей заявки от «{target.nick}».": "No incoming request from «{nick}».",
    "Заявку «{target.nick}» отправил ты сам — дождись её принятия.": "You sent the request to «{nick}» yourself — wait for it to be accepted.",
    "Заявку «{target.nick}» отправил ты сам — её нечем отклонять.": "You sent the request to «{nick}» yourself — nothing to decline.",
    "«{target.nick}» нет в твоём списке друзей.": "«{nick}» is not in your friend list.",
    "«{target.nick}» запретил приглашения в группы.": "«{nick}» has disabled group invitations.",
    "«{target.nick}» уже в этой группе.": "«{nick}» is already in this group.",
    "«{target.nick}» не участник этой группы.": "«{nick}» is not a member of this group.",
    "Неизвестная настройка «{key}».": "Unknown setting «{key}».",
    "Название группы слишком длинное. Максимум {max} символов.": "Group name too long. Max {max} characters.",
    "Сообщение слишком длинное. Максимум {max} символов.": "Message too long. Max {max} characters.",
    "Требования: {min}–{max} символов, латиница, цифры или нижнее подчёркивание.": "Requirements: {min}–{max} chars, latin letters, digits or underscores.",
    "Пароль слишком короткий. Минимум {n} символов.": "Password too short. At least {n} characters.",
    "Пароль слишком длинный. Максимум {n} символов.": "Password too long. Max {n} characters.",
    "Использование: {usage}": "Usage: {usage}",
    "Слишком много строк: максимум {settings.table_max_rows}.": "Too many rows: max {n}.",
    "Слишком много колонок: максимум {settings.table_max_cols}.": "Too many columns: max {n}.",
    "Ячейка слишком длинная: максимум {limit} символов.": "Cell is too long: max {n} characters.",
    "Лимиты: до {settings.table_max_cols} колонок, {settings.table_max_rows} строк, {settings.table_cell_max} символов.": "Limits: up to {c} columns, {r} rows, {m} characters.",
}

#* Compiled template patterns: (regex, [placeholder names in order]).
#/ Скомпилированные шаблоны: (regex, [имена плейсхолдеров по порядку]).
_TPL_CACHE: dict = {}


def _template_pattern(template: str):
    #* Escapes everything except the {placeholders}, which become capture groups.
    #* Names are kept raw (unescaped) so they can be matched against the target.
    #/ Экранируем всё, кроме {плейсхолдеров}, которые становятся capture-группами.
    #/ Имена сохраняются сырыми (без экранирования), чтобы их можно было искать в переводе.
    cached = _TPL_CACHE.get(template)
    if cached is not None:
        return cached

    names: list[str] = []
    safe_map: dict[str, str] = {}
    parts: list[str] = []
    index = 0

    for match in re.finditer(r"\{([^{}]+)\}", template):
        parts.append(re.escape(template[index : match.start()]))
        name = match.group(1)
        if name in safe_map:
            parts.append(f"(?P={safe_map[name]})")
        else:
            safe = f"g{len(names)}"
            safe_map[name] = safe
            names.append(name)
            parts.append(f"(?P<{safe}>.+?)")
        index = match.end()

    parts.append(re.escape(template[index:]))
    compiled = (re.compile("^" + "".join(parts) + "$", re.S), names)
    _TPL_CACHE[template] = compiled
    return compiled


def _fill_template(target: str, values: list[str]) -> str:
    #* Fills the {placeholders} of a translated template in order of first
    #* appearance, reusing a value when the same name appears twice.
    #/ Заполняет {плейсхолдеры} переведённого шаблона по порядку первого
    #/ появления, переиспользуя значение при повторении имени.
    cache: dict[str, str] = {}
    iterator = iter(values)
    parts: list[str] = []
    last = 0
    for match in re.finditer(r"\{[^{}]+\}", target):
        parts.append(target[last : match.start()])
        token = match.group(0)
        if token not in cache:
            cache[token] = next(iterator, "")
        parts.append(cache[token])
        last = match.end()
    parts.append(target[last:])
    return "".join(parts)


#* Translates a single string. Returns it unchanged when lang is not "en".
#/ Переводит одну строку. Возвращает её без изменений, если язык не "en".
def translate(text: str, lang: str | None) -> str:
    if not text:
        return text
    if (lang or get_lang()) != "en":
        return text

    hit = _EN.get(text)
    if hit is not None:
        return hit

    #* Some lines pad a known string with spaces (e.g. "  АККАУНТ" headers).
    #* When the padded form has no entry, translate the stripped core instead.
    #/ Некоторые строки дополняют известную строку пробелами (например «  АККАУНТ»).
    #/ Если с пробелами записи нет — переводим обрезанный текст.
    stripped = text.strip()
    if stripped and stripped != text:
        inner = _EN.get(stripped)
        if inner is not None:
            return text.replace(stripped, inner)

    for template, en in _TPL.items():
        pattern, names = _template_pattern(template)
        match = pattern.match(text)
        if match is None:
            continue
        values = [translate(match.group(f"g{i}") or "", "en") for i in range(len(names))]
        return _fill_template(en, values)
    return text


#* Translates using the language of the current request.
#/ Переводит, используя язык текущего запроса.
def t(text: str) -> str:
    return translate(text, get_lang())
