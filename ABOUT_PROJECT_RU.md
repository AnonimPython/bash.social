# О проекте bash.social

Этот документ подробно объясняет, как устроен проект: архитектура, все папки
и файлы, за что каждый файл отвечает, какие в нём главные функции и классы.
Написан для программистов, которые хотят разобраться в коде или запустить
проект у себя. Если что-то осталось неясным — начинайте с этого файла,
затем заглядывайте в `README.md` (быстрый старт) и `.env.example` (настройки).

---

## 1. Что это за проект

**bash.social** — браузерный «мессенджер-терминал». Вместо кнопок и мыши —
командная строка: пользователь печатает `/register`, `/msg`, `/group create`
и так далее, а сервер отвечает строками в стиле терминала. Сообщения приходят
в реальном времени по WebSocket.

Ключевые особенности:

- Двухшаговый вход: `/login <ник>` → `/password <пароль>`.
- Заявки в друзья с подтверждением (`/adduser` → `/accept` / `/reject`).
- Личные и групповые чаты с непрочитанными счётчиками и живыми уведомлениями.
- Сообщения шифруются при хранении в базе (Fernet).
- Настраиваемые темы терминала (17 тем с CRT-эффектами).
- Полноценная безопасность: Argon2, rate limits, security-заголовки,
  проверка Origin WebSocket, санитизация ввода.
- Никакой телеметрии и внешних запросов; приватность — приоритет.

Стек: Python 3.12 · FastAPI · SQLAlchemy 2 (async) · PostgreSQL · Redis · Docker.

---

## 2. Архитектура проекта: кратко

Проект — монолит в одном Docker-образе (FastAPI-приложение). Данные делятся
между PostgreSQL и Redis по типу хранилища:

- **PostgreSQL** — долговременные данные: пользователи, дружбы, группы,
  участники, сообщения.
- **Redis** — короткоживущие данные: сессии, rate limits, состояние открытого
  чата, история команд, presence (кто онлайн), подтверждения действий.

Поток данных в общем виде:

```
Браузер (static/)
  │  /api/command (HTTP) или /ws (WebSocket)
  ▼
app/api/  (http.py, ws.py) — входные точки, сбор контекста TermContext
  │  dispatch(ctx, raw)
  ▼
app/cli/dispatcher.py — маршрутизация: команда / текст / подтверждение
  │  вызов обработчика команды
  ▼
app/cli/commands/*.py — обработчики команд (только логика диалога)
  │
  ├─► app/services/*.py — бизнес-логика и работа с БД (сервисы не знают о FastAPI)
  ├─► app/security/*.py — шифрование, санитизация, заголовки
  └─► app/utils/*.py    — мелкие помощники (строки вывода, валидация, rate limit)
  │
  ▼
ответ: словарь {"lines": [...], "prompt", "chat", ...}
  │
  ▼
Браузер рисует строки через terminal.js (textContent — XSS не пройдёт)
```

Логика разделена на слои с явными границами:

- **Слой команд** (`app/cli/commands`) знает только о «диалоге» с пользователем:
  собрал аргументы, вызвал сервис, вернул строки для вывода.
- **Слой сервисов** (`app/services`) не зависит от FastAPI и CLI: принимает
  `db` (сессия SQLAlchemy), `redis`, `manager` и делает работу с данными.
- **Слой безопасности** (`app/security`) изолирует всё, что связано с
  криптографией, HTTP-заголовками и проверкой ввода.
- **Утилиты** (`app/utils`) — переиспользуемые мелочи.

---

## 3. Структура проекта

```
bash.social/
├── app/                        # всё приложение
│   ├── api/                    # HTTP и WebSocket точки входа
│   │   ├── http.py             # REST: /api/me, /api/command, /api/commands
│   │   └── ws.py               # WebSocket /ws: реальное время
│   ├── cli/                    # «командная строка» на сервере
│   │   ├── commands/           # обработчики команд (регистрируются декором)
│   │   ├── confirm.py          # механизм подтверждения действий (/y /n)
│   │   ├── context.py          # TermContext и промпт
│   │   ├── dispatcher.py       # главный маршрутизатор каждой строки
│   │   ├── helpers.py          # usage_hint, convert_cli
│   │   ├── parser.py           # разбор строки на команду и аргументы
│   │   ├── registry.py         # реестр команд (@command)
│   │   └── theme_meta.py       # каталог тем терминала
│   ├── models/                 # SQLAlchemy-модели (таблицы)
│   ├── security/               # безопасность: крипто, заголовки, санитизация, WS
│   ├── services/               # бизнес-логика (работа с БД и Redis)
│   ├── static/                 # фронтенд: HTML, CSS, JS
│   ├── tests/                  # автотесты
│   ├── config.py               # настройки (префикс BS_)
│   ├── database.py             # движок SQLAlchemy и создание таблиц
│   ├── exceptions.py           # доменная ошибка CliError
│   ├── main.py                 # точка входа FastAPI
│   ├── realtime.py             # менеджер WebSocket-соединений
│   └── redis_client.py         # асинхронный клиент Redis
├── .env.example                # шаблон конфигурации (все переменные BS_)
├── Dockerfile                  # сборка образа
├── docker-compose.yml          # стек: app + db + redis
├── Makefile                    # команды: compose, run, test, logs, down
├── pyproject.toml              # зависимости и настройки pytest
└── README.md                   # быстрый старт и список команд
```

---

## 4. Входная точка и каркас

### `app/main.py` — сборка приложения

Файл, который запускает uvicorn (`uvicorn app.main:app`).

- `lifespan` — асинхронный контекст: на старте вызывает `init_db()` (создание
  таблиц), на остановке закрывает движок БД.
- `app = FastAPI(...)` — экземпляр приложения.
- `app.add_middleware(SecurityHeadersMiddleware)` — глобальные security-заголовки.
- `app.mount("/static", ...)` — отдача статики (CSS/JS).
- `app.include_router(http_router)` и `app.include_router(ws_router)` — маршруты.
- `GET /` — отдаёт `index.html` (сам терминал).

### `app/config.py` — настройки

Класс `Settings` (pydantic-settings). Читает переменные окружения с префиксом
`BS_` и файл `.env`. Функция `get_settings()` с `lru_cache` — единый объект
`settings` на всё приложение.

Что можно настроить (подробно в разделе 10):

- подключения: `BS_DATABASE_URL`, `BS_REDIS_URL`;
- сессии: `BS_SESSION_TTL`, `BS_MAX_SESSIONS`;
- rate limits: `BS_REGISTER_*`, `BS_LOGIN_*`, `BS_PASSWORD_*`, `BS_MSG_*`,
  `BS_CMD_*`, `BS_WS_*`;
- ограничения ввода: `BS_MAX_INPUT`, `BS_MAX_MSG`, `BS_MAX_WS_MESSAGE`,
  `BS_PAGE_SIZE`, `BS_HIST_LEN`;
- язык, тема, регистрация: `BS_DEFAULT_LANG`, `BS_DEFAULT_THEME`,
  `BS_REGISTER_ENABLED`;
- границы имён и паролей: `BS_NICK_MIN`/`BS_NICK_MAX`,
  `BS_PASSWORD_MIN`/`BS_PASSWORD_MAX`, `BS_GROUP_NAME_MAX`;
- безопасность: `BS_ALLOWED_ORIGINS`, `BS_ENCRYPTION_KEY`, `BS_CONFIRM_TTL`.

### `app/database.py` — база данных

- `Base` — декларативная база SQLAlchemy, от неё наследуются все модели.
- `engine` — асинхронный движок (asyncpg для PostgreSQL, aiosqlite для тестов).
- `session_factory` — фабрика асинхронных сессий.
- `init_db()` — `Base.metadata.create_all` при старте. На текущий момент это
  заменяет миграции; в планах — Alembic.

### `app/redis_client.py` — клиент Redis

`redis_client` — асинхронный клиент (redis.asyncio) с `decode_responses=True`.
Используется всеми сервисами для сессий, rate limits, presence и прочего.

### `app/realtime.py` — реальное время

Класс `ConnectionManager` хранит соответствие `user_id → набор WebSocket`:

- `connect(uid, ws)` / `disconnect(uid, ws)` — привязка и отвязка сокета;
- `is_online(uid)` — проверка presence;
- `send_to_user(uid, payload)` — пуш одному пользователю на все его сокеты;
- `send_to_members(ids, skip_id, payload)` — пуш группе, кроме отправителя.

`manager` — синглтон процесса. Важно: это in-memory менеджер, он работает
внутри одного процесса uvicorn (при нескольких процессах потребуется Redis
Pub/Sub).

### `app/exceptions.py` — доменные ошибки

`CliError(*items)` — ошибка слоя сервисов и команд. `items` — смесь обычных
строк и готовых словарей строк вывода. Диспетчер превращает её в красные
строки для пользователя; внутренние детали наружу не уходят.

---

## 5. API слой (`app/api/`)

### `app/api/http.py` — REST-маршруты

- `GET /api/me` — восстановление сессии: по токену (`Authorization: Bearer`
  или `?token=`) возвращает профиль, промпт, открытый чат и тему.
- `GET /api/commands` — список всех команд (имя, алиасы, usage, help) для
  клиентской подсказки и tab-completion.
- `POST /api/command` — запасной транспорт без WebSocket: тело
  `{"input": "...", "token": "..."}`; собирает `TermContext`, вызывает
  `dispatch()` и возвращает payload. Ошибки логируются (`logger.exception`)
  без показа пользователю внутренностей.

Здесь же хелперы `_ip_of(request)` и `_bearer_token(request)`.

### `app/api/ws.py` — WebSocket-канал

`/ws` — основной канал реального времени. Что происходит с каждым сокетом:

1. Проверка Origin (`origin_is_allowed`) и rate limit на подключения.
2. Цикл чтения сообщений. Сообщения бывают двух типов:
   - `{"type": "auth", "token": ...}` — привязка сокета к пользователю
     (регистрируется в `manager`, добавляется в `presence:online`);
   - `{"type": "cmd", "input": ..., "token": ...}` — команда: вызывается
     `dispatch()`, ответ уходит `send_json`.
3. Размер сырого сообщения проверяется до парсинга JSON; лимит —
   `settings.max_ws_message`.
4. При закрытии сокета пользователь отвязывается и убирается из presence.

Функции-хелперы: `_bind_socket` (auth + регистрация в presence),
`_drop_presence`, `_client_ip`.

---

## 6. Командная строка (`app/cli/`)

### `app/cli/parser.py` — разбор строк

- `split_command(raw)` — возвращает `(имя, остаток)`. Строка со `/` — команда,
  всё остальное — «обычный текст» (сообщение в чате).
- `split_args(rest)` — разбивка на аргументы через `shlex.split` (уважает
  кавычки).
- `strip_quotes(text)` — снимает одну пару обрамляющих кавычек.
- `parse_page(token)` — безопасный парсинг номера страницы.

### `app/cli/registry.py` — реестр команд

- `Command` — dataclass: `name`, `handler`, `usage`, `help`, `group`, `aliases`,
  `auth`, `public`, `self_help`.
- `COMMANDS` — словарь `имя → Command` (с алиасами).
- `REGISTERED` — список в порядке регистрации (для `/help` и `/api/commands`).
- `command(...)` — декоратор: регистрирует обработчик. Главный механизм
  расширения: чтобы добавить команду, достаточно обернуть функцию.

### `app/cli/context.py` — контекст запроса

- `build_prompt(nick, chat)` — строка приглашения вида
  `alex@bash.social:team$` или `guest@bash.social:~$`.
- `load_chat(redis, uid)` / `save_chat(redis, uid, chat)` — какой чат открыт
  у пользователя (хранится в Redis, ключ `chat:user:{uid}`).
- `TermContext` — dataclass, который живёт на время обработки одной команды:
  `redis`, `db_factory`, `manager`, `ip`, `token`, `user`, `chat`, `cmd`,
  `theme`, `lang`, `session_payload`, `logout`. Метод `open_db()` —
  короткая запись для получения сессии БД.

### `app/cli/dispatcher.py` — главный маршрутизатор

`dispatch(ctx, raw)` — точка входа для любой строки:

1. Восстанавливает пользователя по токену (`_load_user`), грузит открытый чат.
2. Пишет команду в серверную историю (если команда «историруемая» —
   приватные `/password`, `/msg`, `/contact` и простой текст не пишутся).
3. Проверяет rate limit на команды.
4. Маршрутизация:
   - простой текст → `send_text` (сообщение в активный чат);
   - `/y` и `/n` → `_handle_confirm` (подтверждение действия);
   - команда из `COMMANDS` → её обработчик;
   - неизвестная команда → вежливая ошибка.
5. Оборачивает результат в payload: строки вывода, промпт, чат, тему, язык,
   сессию, флаг `logout`.

Также здесь `_help_of` (универсальная справка `/команда help`),
`_convert_error` (CliError → строки), `out()` (сборка payload для клиента).

### `app/cli/confirm.py` — подтверждение действий

Механизм для опасных действий (например `/delete_account`):

- `request(redis, uid, action, **extra)` — сохраняет ожидающее действие
  в Redis по ключу `confirm:{uid}` с TTL `confirm_ttl`.
- `peek(redis, uid)` — посмотреть, есть ли ожидающее действие.
- `resolve(redis, uid)` — получить и удалить (действие исполняется один раз).

### `app/cli/helpers.py` — мелочи

- `usage_hint(ctx)` — стандартный ответ «Не хватает аргументов» с usage.
- `convert_cli(exc)` — превращает `CliError` в список строк вывода.

### `app/cli/theme_meta.py` — каталог тем

`THEMES` — список кортежей `(имя, название, описание)` для 17 тем
(kali, macos, green, amber, crt, dos, matrix, retro, hacker, paper,
solarized, phantom, vscode, vim, xcode, tokyonight, dracula).
`theme_exists(name)` и `theme_desc(name)` — проверка и описание.

### `app/cli/commands/` — обработчики команд

Каждый файл регистрирует свои команды через декоратор `@command(...)`.
Общий контракт: `async def handler(ctx, args) -> list` (список словарей-строк).
Если команда требует авторизации по умолчанию (`auth=True`), диспетчер
проверит `ctx.user` сам.

**`auth.py`** — аккаунт:

- `cmd_register` — `/register <ник> <пароль>` (вход автоматический).
- `cmd_login` / `cmd_password` — двухшаговый вход.
- `cmd_logout` — завершение сессии (запрещено в чате).
- `cmd_whoami` — профиль: друзья, непрочитанные, тема, политики.
- `cmd_whois` — публичная карточка другого пользователя.

**`friends.py`** — поиск и друзья:

- `cmd_adduser` — отправить заявку в друзья + живое уведомление адресату.
- `cmd_accept` — принять заявку + уведомление отправителю.
- `cmd_reject` (алиас `deny`) — отклонить заявку + уведомление.
- `cmd_requests` — список входящих и исходящих заявок.
- `cmd_deluser` — удалить друга / отменить свою заявку.
- `cmd_find` — поиск по части ника.
- `cmd_ls` — универсальные списки: `user`, `my_users` (друзья), `groups`,
  `unread`. Вспомогательные `ls_users`, `ls_friends`, `ls_groups`, `ls_unread`.

**`chat.py`** — сообщения:

- `send_text(ctx, text)` — общий отправитель для простого текста и `/msg`
  (проверка лимитов, санитизация, шифрование, пуш получателю).
- `cmd_contact` (алиас `open`) — открыть личный чат и показать историю.
- `cmd_msg` — отправить сообщение в текущий чат.
- `cmd_leave` — выйти из чата + уведомление собеседнику/участникам.

**`groups.py`** — группы:

- `cmd_group` — подкоманды: `help`, `create`, `join`, `invite`, `leave`,
  `kick`, `rename`, `members`, `delete`; код группы открывает её напрямую.
- `cmd_mk_group` — сокращение для создания.
- Внутренние `group_create`, `group_enter`, `group_invite`, `group_leave`,
  `group_delete`, `group_kick`, `group_rename`, `group_members_list`,
  `group_help_lines`.

**`settings.py`** — настройки:

- `cmd_settings` — показать настройки; подкоманды `set`, `security`, `help`.
- `show_settings` — вывод текущих значений.
- `settings_help` — справочная таблица.

**`themes.py`** — темы:

- `cmd_theme` — текущая тема, `help`/`ls` (список), смена темы.

**`account.py`** — безопасность и язык:

- `cmd_delete_account` — красное предупреждение + подтверждение `/y` или `/n`.
- `cmd_security` (алиас `sec`) — шифрование, пароль, сессии, язык.
- `cmd_language` (алиас `lang`) — смена языка интерфейса (`ru`/`en`).

**`system.py`** — системные:

- `cmd_help` — список команд по группам или справка по одной команде.
- `cmd_clear` (алиас `cls`) — очистка экрана.
- `cmd_history` — последние введённые команды из серверной истории.
- `GROUP_ORDER` — порядок секций в `/help`.

**`__init__.py`** — импортирует все подмодули команд (только так декораторы
срабатывают и команды попадают в реестр).

---

## 7. Сервисы (`app/services/`)

Сервисы не знают о FastAPI и CLI — они принимают `db`, `redis`, `manager`
явными аргументами. Это делает их легко тестируемыми.

### `auth_service.py` — регистрация и вход

- `register_user(db, redis, nick, password, ip)` — валидация, rate limit,
  проверка уникальности ника, хэш пароля (Argon2), создание сессии.
- `start_login(redis, ip, raw_nick)` — первый шаг: сохраняет ник
  в Redis (`login:{ip}`) с TTL, применяет rate limit.
- `finish_login(db, redis, ip, password)` — второй шаг: сверка пароля,
  создание сессии, удаление ожидающего входа.
- `_reject_nick_in_password` — ник не должен входить в пароль.

### `session_service.py` — сессии в Redis

Ключи: `sess:{token}` → `user_id` и `user_sess:{uid}` → список токенов.

- `create_session(redis, user)` — новый случайный токен, запись с TTL,
  добавление в индекс и обрезка лишних (`_trim_sessions`).
- `_trim_sessions` — держит не больше `max_sessions` сессий: самая старая
  вытесняется (чтобы украденный токен не жил вечно).
- `destroy_session(redis, token)` — удаляет токен и его слот в индексе.
- `session_user(db, redis, token)` — восстановление пользователя по токену.

### `user_service.py` — пользователи

- `get_user_by_nick(db, nick)` — точный поиск по нику.
- `list_users(db, page)` / `search_users(db, term, page)` — списки и поиск
  с пагинацией.
- `pages_for(total)` — количество страниц.

### `friendship_service.py` — дружба и заявки

Модель дружбы — одна строка на пару. Принятые связи симметричны и хранятся
канонически `(min, max)`; заявки хранятся как `(отправитель, получатель)`,
чтобы знать направление. Статусы: `pending` (заявка) и `accepted` (друзья).

- `pair_row(db, a, b)` — строка связи в любом направлении.
- `are_friends(db, a, b)` — true только если статус `accepted`.
- `send_request(db, me, nick)` — создать заявку (с проверками: сам себе,
  уже друзья, заявка уже есть).
- `accept_request(db, me, nick)` / `reject_request(db, me, nick)` — принять
  или отклонить входящую заявку.
- `remove_friend(db, me, nick)` — удалить друга или отменить свою заявку.
- `friend_ids_of`, `friends_count`, `list_friends` — друзья только со
  статусом `accepted`.
- `incoming_requests`, `outgoing_requests`, `pending_incoming_count` —
  заявки для `/requests`.

### `chat_service.py` — сообщения

- `send_dm(db, manager, sender, receiver, text)` — личное сообщение:
  проверка политики получателя, санитизация, шифрование, сохранение,
  живой пуш.
- `send_group_message(db, manager, sender, group_id, text)` — групповое
  сообщение + пуш всем участникам, кроме отправителя.
- `message_text(msg)` — расшифровка текста для отображения.
- `fetch_dm_history` / `fetch_group_history` — история (последние N).
- `mark_dm_read` / `mark_group_read` — сброс непрочитанного.
- `unread_per_sender`, `unread_dm_total`, `group_member_ids` — счётчики.
- Хелперы: `peer_key(a, b)` — канонический ключ лички `"мин:макс"`,
  `fmt_clock(dt)` / `fmt_date(dt)` — форматирование времени.

### `group_service.py` — группы

- `create_group` — создание с уникальным слагом (код для входа).
- `join_group` — вступление по коду.
- `invite_group` — приглашение только создателем, с учётом `allow_invites`.
- `delete_group` — удаление комнаты вместе с сообщениями и участниками.
- `leave_group`, `kick_group`, `rename_group` — остальные операции.
- `role_of` — роль участника (`owner` / `admin` / `member`).
- `group_by_slug` / `group_by_id` — поиск.
- `group_members`, `group_member_count`, `my_groups` — списки.
- `unread_group` / `mark_group_read` — непрочитанные через курсор
  `last_read_id` у участника.

### `settings_service.py` — настройки пользователя

- `get_settings(user)` — словарь текущих значений.
- `set_setting(db, user, key, value)` — изменение с валидацией:
  `allow_messages` (everyone/friends/nobody), `allow_invites` (on/off),
  `lang` (ru/en). Неизвестный ключ → `CliError`.

### `account_service.py` — удаление аккаунта

- `delete_account(db, redis, user)` — полное удаление: личные сообщения
  в обе стороны, свои группы (с перепиской и участниками), членство в чужих
  группах, дружбы, самого пользователя; в Redis — состояние чата, история,
  подтверждения, presence и все сессии.

---

## 8. Модели данных (`app/models/`)

Модели наследуются от `app.database.Base`. Импорт всех моделей в
`models/__init__.py` нужен, чтобы `create_all` видел их все.

### `user.py` — `User` (таблица `users`)

- `nick` — уникальный ник (5–15 символов).
- `password_hash` — хэш Argon2 (никогда не уходит за пределы сервисного слоя).
- `theme` — имя темы терминала.
- `lang` — язык интерфейса (`ru`/`en`).
- `allow_messages` — политика лички: `everyone` / `friends` / `nobody`.
- `allow_invites` — можно ли приглашать в группы.
- `created_at` — дата регистрации.

### `friendship.py` — `Friendship` (таблица `friendships`)

- `user_id` / `friend_id` — пара пользователей.
- `status` — `pending` или `accepted`.
- Уникальность пары (`uq_friendship_pair`).

### `group.py` — `Group` и `GroupMember`

`Group` (таблица `groups`):

- `name` — название группы (до 40 символов).
- `slug` — уникальный код-приглашение (6 символов base36).
- `owner_id` — создатель.

`GroupMember` (таблица `group_members`):

- `group_id` / `user_id` — участник.
- `role` — `owner` / `admin` / `member`.
- `last_read_id` — курсор прочитанного для счётчика непрочитанных.

### `message.py` — `Message` (таблица `messages`)

- `kind` — `dm` или `group`.
- `sender_id` — отправитель.
- `peer_key` — канонический ключ лички `"мин:макс"` (для dm).
- `receiver_id` — получатель (для dm).
- `group_id` — группа (для group).
- `text` — зашифрованный текст сообщения.
- `created_at` — время.
- `read_at` — метка прочитанного (NULL = непрочитано).
- Индексы: `ix_msg_peer_time`, `ix_msg_group_time`.

---

## 9. Безопасность (`app/security/`)

### `crypto.py` — криптография

- `hash_password` / `verify_password` — Argon2 (`time_cost=3`,
  `memory_cost=65536`, `parallelism=4`; параметры не снижать).
- `new_session_token` — случайный токен сессии (`secrets.token_urlsafe(32)`).
- `new_slug` — код группы (base36).
- `encrypt_text` / `decrypt_text` — Fernet (AES-128-CBC + HMAC). Ключ —
  SHA-256 от `BS_ENCRYPTION_KEY`; если ключ не задан, используется
  dev-заглушка. `decrypt_text` при неудаче возвращает строку как есть —
  старые незашифрованные сообщения не превращаются в мусор.

### `middleware.py` — HTTP-заголовки

`SecurityHeadersMiddleware` (Starlette) добавляет в каждый ответ:
CSP (строгий `'self'`), `X-Content-Type-Options`, `X-Frame-Options`,
`Referrer-Policy`, `Permissions-Policy`, COOP/CORP, и HSTS если запрос
пришёл по HTTPS.

### `sanitize.py` — санитизация текста

`sanitize_text(text)` — вырезает управляющие символы (кроме `\n` и `\t`),
чтобы в чат нельзя было протащить escape-последовательности терминала.

### `websocket.py` — защита WebSocket

- `origin_is_allowed(websocket, allowed_origins)` — проверка Origin:
  по умолчанию тот же хост + localhost/127.0.0.1; можно задать список.
- `payload_too_big(raw, limit)` — проверка размера до парсинга JSON.

### `__init__.py` — фасад

Переэкспортирует всё нужное (хэши, токены, шифрование, middleware,
санитизацию, WS-проверки), чтобы код снаружи не зависел от внутренних путей.

---

## 10. Утилиты (`app/utils/`)

### `lines.py` — строители строк вывода

Все команды возвращают список таких словарей, а клиент их рендерит.
Стили: `plain`, `ok`, `err`, `warn`, `accent`, `dim`, `head`, `banner`,
`clear`. Для строки с цветными отрезками — `seg(style, text)` и
`mixed(*segs)` (например, «ник: текст время»).

### `ratelimit.py` — rate limit на Redis

`check(redis, key, limit, window)` — фиксированное окно: инкремент счётчика,
на первом обращении ставится TTL. Возвращает True, если лимит не превышен.
`reset(redis, key)` — сброс.

### `validators.py` — валидация

- `normalize_nick` / `validate_nick` — ник: 5–15 символов, латиница/цифры/`_`.
- `validate_password` — пароль от 8 до 128 символов.

---

## 11. Фронтенд (`app/static/`)

### `index.html`

Разметка терминала: «окно» с шапкой, областью вывода, строкой ввода,
подсказкой, статусбаром (статус WebSocket, тема, часы) и слоями CRT-эффектов.
Подключает `terminal.css`, `themes.css`, `effects.js`, `terminal.js`.
Кэш стилей сбрасывается параметром `?v=N` — увеличивайте его при правках CSS.

### `css/terminal.css`

Базовая вёрстка терминала: окно, строки, цвета стилей (`plain`, `err`,
`ok`, `dim`, `accent`, `notice`, `echo`), контекстная переменная
`data-theme` для выбора палитры.

### `css/themes.css`

Палитры для всех 17 тем (по `data-theme="<имя>"`) и визуальные эффекты
(сканлайны, виньетка, стекло, мерцание, шум).

### `js/terminal.js`

Главный клиент:

- состояние `state`: токен, тема, ник, промпт, открытый чат, история;
- `init` — восстановление сессии (`/api/me`), загрузка списка команд
  (`/api/commands`), подключение к `/ws`, запуск часов;
- `connect` / `scheduleReconnect` — WebSocket с авто-переподключением;
- `send` — отправка: через WS, а если сокета нет — через `POST /api/command`;
- `handle` — маршрутизация входящих сообщений: `auth_ok`, `out`, `msg`,
  `notice`, `err`;
- `handleOut` — применяет payload команды: сессия, логаут, тема, промпт,
  чат, строки вывода;
- `handleMsg` — живое сообщение: в активном чате печатается сразу, иначе
  уведомление с подсказкой как ответить;
- `handleNotice` — уведомления: заявка в друзья, принятие/отклонение,
  выход из чата;
- `submit` / `onKey` / `navHist` / `complete` — ввод, история (7 команд
  в sessionStorage), tab-completion;
- `PRIVATE_CMDS` — `/password`, `/msg`, `/contact` не сохраняются в историю;
  `/password` маскируется как `******`;
- `applyTheme` — применение темы и эффектов.

### `js/effects.js`

CRT-эффекты по теме: сканлайны, виньетка, выпуклое стекло, мерцание, шум
(`drawNoise`), матричный дождь (`drawMatrix`). Работает через canvas
и CSS-классы; подключает активные эффекты через `applyThemeFx(name)`.

---

## 12. Тесты (`app/tests/`)

Запуск: `make test` или `python -m pytest -q`. Тесты используют фикстуру
`env`, которая поднимает in-memory SQLite и заглушки Redis/менеджера сокетов.

### `conftest.py`

- `FakeRedis` — заглушка Redis в памяти: только те команды, что реально
  используются (`get/set/delete/incr/expire`, списки, множества).
- `StubManager` — вместо реальных сокетов записывает отправки в
  `manager.sent` в виде `("user", uid, payload)` или
  `("group", member_ids, skip_id, payload)`.
- `env` — фикстура: SQLite-движок, фабрика сессий, `make_ctx(ip, token)`
  для создания контекстов команд.

### `test_terminal.py`

Потоковые тесты через `dispatch()`: регистрация, вход/выход, друзья с
заявками, личные и групповые чаты, политики сообщений, настройки, `/ls`.

### `test_notifications.py`

Проверяет живые уведомления: заявка в друзья и её принятие/отклонение,
уведомления о выходе из чата.

### `test_security.py`

Безопасность: ник в пароле отклоняется, лимит сессий, история не хранит
приватное, санитизация текста, security-заголовки и проверки WebSocket.

---

## 13. Конфигурация и Docker

### Настройки через `.env`

Все переменные с префиксом `BS_` (см. `.env.example`). Значения по
умолчанию заданы в `app/config.py`, поэтому для запуска достаточно почти
ничего — но в продакшене обязательно задать `BS_ENCRYPTION_KEY` и
`BS_DATABASE_URL`.

### `docker-compose.yml`

Три сервиса:

- `db` — PostgreSQL 16 (`postgres:16-alpine`), пользователь/пароль/база `bs`.
  Хост-порт 5433 → контейнер 5432 (порт 5432 на хосте занят системным
  PostgreSQL — не трогать). Том `pgdata` для данных.
- `redis` — Redis 7 с `appendonly yes` (сохранение на диск).
- `app` — сборка из `Dockerfile`, переменные из `.env`, ждёт готовности
  db и redis через healthcheck. Порт 8000.

### `Dockerfile`

Python 3.12-slim. Сначала ставятся зависимости (`pip install .`), затем
копируется исходник `app/` — так слой кэша живёт при правках кода.
Команда запуска: `uvicorn app.main:app --host 0.0.0.0 --port 8000`.

### `Makefile`

- `make compose` — собрать и поднять стек;
- `make setup` — локальная установка с dev-зависимостями;
- `make run` — локальный запуск uvicorn;
- `make test` — прогнать тесты;
- `make logs` / `make down` — логи и остановка.

---

## 14. Redis: какие ключи используются

| Ключ            | Формат       | Назначение                                                                                                      |
| ------------------- | ------------------ | ------------------------------------------------------------------------------------------------------------------------- |
| `sess:{token}`    | строка       | сессия:`token → user_id` (TTL `session_ttl`)                                                                   |
| `user_sess:{uid}` | список       | индекс активных сессий пользователя                                                       |
| `login:{ip}`      | строка       | ожидающий второй шаг входа (`/login` → `/password`)                                           |
| `rl:*`            | счётчик     | rate limits:`rl:register:{ip}`, `rl:login:{ip}`, `rl:pass:{ip}`, `rl:msg:{uid}`, `rl:cmd:{uid}`, `rl:ws:{ip}` |
| `chat:user:{uid}` | JSON               | открытый чат пользователя                                                                          |
| `hist:{uid}`      | список       | серверная история команд (не приватные)                                                  |
| `presence:online` | множество | кто сейчас онлайн (user_id)                                                                                |
| `confirm:{uid}`   | JSON               | ожидающее подтверждение действия (`/delete_account`)                                      |

---

## 15. Как добавить новую команду

1. Создайте файл в `app/cli/commands/` (или добавьте функцию в подходящий).
2. Оберните обработчик декоратором `@command(...)`:
   ```python
   @command(
       "mycmd",
       usage="/mycmd <аргумент>",
       help="Короткая справка.",
       group="НАЗВАНИЕ СЕКЦИИ",
   )
   async def cmd_mycmd(ctx, args):
       if not args:
           return usage_hint(ctx)
       # бизнес-логика, работа с ctx.open_db() и ctx.redis
       return [ok("Готово.")]
   ```
3. Импортируйте модуль в `app/cli/commands/__init__.py`, чтобы декоратор
   сработал.
4. Команда автоматически появится в `/help` и `/api/commands` (tab-completion
   в клиенте).
5. Если у команды много подкоманд — выставьте `self_help=True` и обработайте
   `help` сами, как в `/theme` и `/group`.

Если команда изменяет данные — не пишите SQL прямо в команде: вынесите
функцию в подходящий сервис `app/services/`.

---

## 16. Как это запустить

```bash
cp .env.example .env          # настроить при необходимости
make compose                  # docker compose up -d --build
# открыть http://localhost:8000
```

Без Docker:

```bash
make setup                    # pip install -e ".[dev]"
redis-server --daemonize yes
BS_DATABASE_URL="sqlite+aiosqlite:///./dev.db" make run
```

Тесты:

```bash
make test
```
