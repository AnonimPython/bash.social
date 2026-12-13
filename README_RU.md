# bash.social

<p align="center">
  <img src="screenshots/logo.jpeg" alt="Логотип bash.social">
</p>

Браузерный «терминал-мессенджер». Никакой мыши и кнопок: регистрация, друзья,
личные и групповые чаты, настройки — всё через команды в командной строке.
Сообщения приходят в реальном времени по WebSocket и шифруются при хранении.

Стек: Python 3.12 · FastAPI · SQLAlchemy 2 (async) · PostgreSQL · Redis · Docker.

Подробное устройство проекта: [ABOUT_PROJECT_RU.md](ABOUT_PROJECT_RU.md).
English description: [README.md](README.md).

## Что внутри

- Двухшаговый вход: `/login <ник>` → `/password <пароль>`.
- Заявки в друзья с подтверждением: `/adduser` → `/accept` / `/reject`.
- Личные и групповые чаты с живыми уведомлениями и счётчиками непрочитанного.
- Шифрование сообщений в БД (Fernet), пароли — Argon2.
- Rate limits, security-заголовки, проверка Origin у WebSocket.
- 17 тем терминала с CRT-эффектами.
- Никакой телеметрии, внешних запросов и cookies.

## Скриншоты

Терминал — это полноценное окно браузера без кнопок: каждое действие — команда.
Вот как это выглядит на практике.

### Команды

**Начало работы**

<p align="center">
  <img src="screenshots/commands/help.png" alt="Полный список команд — /help">
</p>
<p align="center"><em>Все команды по разделам, у каждой — подсказка: <code>/help</code>.</em></p>

<p align="center">
  <img src="screenshots/commands/whoami.png" alt="Карточка твоего аккаунта — /whoami">
</p>
<p align="center"><em>Твой аккаунт: ник, статус, друзья, непрочитанные: <code>/whoami</code>.</em></p>

<p align="center">
  <img src="screenshots/commands/whois-user-info.png" alt="Публичная карточка другого пользователя — /whois">
</p>
<p align="center"><em>Публичная карточка любого пользователя сети: <code>/whois ник</code>.</em></p>

**Друзья и поиск**

<p align="center">
  <img src="screenshots/commands/users_list.png" alt="Все пользователи сети — /ls user">
</p>
<p align="center"><em>Все аккаунты в сети: <code>/ls user</code>.</em></p>

<p align="center">
  <img src="screenshots/commands/friends_users.png" alt="Друзья со статусом онлайн — /ls my_users">
</p>
<p align="center"><em>Твои друзья со статусом онлайн / офлайн: <code>/ls my_users</code>.</em></p>

<p align="center">
  <img src="screenshots/commands/find.png" alt="Поиск по нику — /find">
</p>
<p align="center"><em>Поиск по части ника, без точного совпадения: <code>/find</code>.</em></p>

**Настройки, язык и темы**

<p align="center">
  <img src="screenshots/commands/settings.png" alt="Настройки аккаунта — /settings">
</p>
<p align="center"><em>Настройки аккаунта с подсказками прямо в выводе: <code>/settings</code>.</em></p>

<p align="center">
  <img src="screenshots/commands/language.png" alt="Язык интерфейса — /language">
</p>
<p align="center"><em>Смена языка интерфейса: <code>/language</code>.</em></p>

<p align="center">
  <img src="screenshots/commands/theme_list.png" alt="Каталог тем — /theme ls">
</p>
<p align="center"><em>Полный каталог тем с описаниями: <code>/theme ls</code>.</em></p>

**История команд**

<p align="center">
  <img src="screenshots/commands/history-of-commands.png" alt="История команд — /history">
</p>
<p align="center"><em>Последние набранные команды (до 20): <code>/history</code>.</em></p>

### Темы

Семнадцать встроенных тем. Каждая меняет приглашение, палитру и CRT-эффекты:

<p align="center">
  <img src="screenshots/themes/macos.png" alt="Тема Apple Terminal">
  <br><strong>Apple Terminal</strong> — полупрозрачное тёмное окно терминала macOS
</p>

<p align="center">
  <img src="screenshots/themes/amber.png" alt="Тема Amber Phosphor">
  <br><strong>Amber Phosphor</strong> — янтарный фосфор, как в терминале Fallout
</p>

<p align="center">
  <img src="screenshots/themes/crt.jpg" alt="Тема CRT TV">
  <br><strong>CRT TV</strong> — старый телевизор: рябь, выпуклое стекло, мерцание
</p>

<p align="center">
  <img src="screenshots/themes/hacker.jpg" alt="Тема Hacker">
  <br><strong>Hacker</strong> — неоновая зелень со свечением
</p>

<p align="center">
  <img src="screenshots/themes/matrix.jpg" alt="Тема Matrix">
  <br><strong>Matrix</strong> — зелёный дождь из кода
</p>

<p align="center">
  <img src="screenshots/themes/paper.png" alt="Тема Paper Terminal">
  <br><strong>Paper Terminal</strong> — светлая тема, бумага и краска
</p>

<p align="center">
  <img src="screenshots/themes/phantom.png" alt="Тема Phantom">
  <br><strong>Phantom</strong> — белый текст на глубоком чёрном, призрачный вайб
</p>

<p align="center">
  <img src="screenshots/themes/retro.png" alt="Тема Windows Retro">
  <br><strong>Windows Retro</strong> — голубой фон старого окна Command Prompt
</p>

<p align="center">
  <img src="screenshots/themes/tokyonight.png" alt="Тема Tokyo Night">
  <br><strong>Tokyo Night</strong> — неоновая ночная палитра TokyoNight
</p>

## Roadmap (план развития)

Легенда: `[x]` сделано · `[ ]` в плане. Галочки обновляются по мере развития.

**Ядро мессенджера**

- [X] Регистрация, двухшаговый вход, сессии в Redis.
- [X] Личные переписки с живыми уведомлениями и счётчиками непрочитанного.
- [X] Группы: создать, вступить, пригласить, кикнуть, переименовать, выйти, удалить.
- [X] Заявки в друзья с `/accept` / `/reject`.
- [X] Настройки (профиль, тема, `/language`), просмотр безопасности, `/delete_account`.
- [X] `/clear_chat` стирает историю чата, а сам чат продолжает работать.
- [X] Чёрный список с подтверждением: `/block` (через `/y`) и `/unblock`.
- [X] Настройка `notifications`: живые уведомления о сообщениях вкл/выкл, не чаще одного от отправителя в 5 минут.
- [X] Случайное приветствие при входе и онлайн-статус в списке друзей.
- [X] 37 автотестов проходят (`make test`) + 77 E2E-сценариев против живого HTTP/WebSocket-стека (покрыты все команды: вход, друзья, чаты, группы, блокировки, настройки, система).

**Инфраструктура и качество**

- [ ] Alembic-миграции вместо `create_all`.
- [X] CI: pytest в GitHub Actions.
- [ ] E2E-проверка лаунчера (`start.sh` / `start.bat` / `make start`) на всех трёх ОС.

**Следующие функции**

- [ ] Редактирование и удаление сообщений (с уведомлениями).
- [ ] Индикатор набора текста и прочитанные сообщения.
- [ ] Передача прав администратора группы.
- [ ] Локализация клиента по `/language`.
- [ ] Полнотекстовый поиск по чатам (`/search`).
- [ ] Горизонтальное масштабирование через Redis Pub/Sub.

## Требования

Нужно ровно одно из двух: **либо Docker (с Docker Compose), либо Python 3.11+
и установленный Redis**. PostgreSQL не обязателен — для локальной разработки
подойдёт SQLite.

Проект всегда работает как три отдельных сервиса (это нормально):

| Сервис | Что это                                                                                |
| ------------ | -------------------------------------------------------------------------------------------- |
| `app`      | сам терминал — процесс FastAPI (uvicorn)                                  |
| `db`       | база PostgreSQL (для локальной разработки подойдёт SQLite) |
| `redis`    | отдельный сервер для сессий, rate limits, presence                   |

## Запуск одной командой

Лаунчер сам выбирает путь: если работает Docker Compose — поднимает все три
сервиса в контейнерах; иначе запускает нативно (поднимает Redis, создаёт
`.venv`, ставит зависимости, запускает uvicorn — и автоматически берёт SQLite,
если локального PostgreSQL нет).

| ОС    | Одна команда                                             |
| ------- | ------------------------------------------------------------------- |
| macOS   | `make start` или `./start.sh`                                |
| Linux   | `./start.sh` или `make start`                                |
| Windows | `start.bat` (двойной клик или `start.bat` в cmd) |

Пример (macOS / Linux):

```bash
git clone https://github.com/AnonimPython/bash.social.git bash.social
cd bash.social
make start
```

Что делает `make start`: создаёт `.env` из `.env.example`, если его ещё нет, и
делегирует запуск скрипту `./start.sh`. Если Docker не найден — переходит на
нативный путь с подсказкой про SQLite. Пользователи Windows просто запускают
`start.bat`.

Открыть в браузере http://localhost:8000 и зарегистрироваться:

```
/register alice secret123
```

## Путь Docker (подробно)

Установка Docker для вашей ОС:

| ОС               | Как поставить                                                                                                                                                                                             |
| ------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| macOS              | [Docker Desktop](https://www.docker.com/products/docker-desktop/) (или `brew install --cask docker`), либо OrbStack. Или бесплатно: `brew install docker docker-compose colima && colima start` |
| Windows            | [Docker Desktop](https://www.docker.com/products/docker-desktop/) (бэкенд WSL2). Или `winget install Docker.DockerDesktop`                                                                                  |
| Ubuntu/Debian/Kali | `sudo apt update && sudo apt install -y docker.io docker-compose-v2` и `sudo usermod -aG docker $USER` (перезайти в систему)                                                                    |
| Arch               | `sudo pacman -S docker docker-compose` и `sudo systemctl enable --now docker`                                                                                                                                    |

Проверка: `docker --version` и `docker compose version`.

Контейнеры и порты:

| Контейнер | Внутренний адрес | Порт на хосте                                                                    |
| ------------------ | ------------------------------- | ------------------------------------------------------------------------------------------- |
| `app`            | :8000                           | 8000                                                                                        |
| `db`             | db:5432                         | **5433** (5432 на хосте обычно занят системным PostgreSQL) |
| `redis`          | redis:6379                      | 6379                                                                                        |

Если порты заняты — поменяйте их в `docker-compose.yml` (левая часть
`"порт_хоста:порт_контейнера"`).

Полезные команды:

```bash
docker compose ps               # состояние контейнеров
docker compose logs -f app      # следить за логами приложения
docker compose logs -f db       # лог базы
docker compose down             # остановить (данные останутся в томе pgdata)
docker compose down -v          # остановить и удалить том с базой (все данные!)
docker compose up -d --build    # пересобрать после правок кода
```

## Нативный запуск без Docker

Redis (и желательно PostgreSQL) ставятся прямо в систему. Нужен Python 3.11
или новее.

### macOS

```bash
brew update
brew install python@3.12 redis postgresql@16
brew services start redis
brew services start postgresql@16

createuser -P bs            # ввести пароль bs
createdb -O bs bashsocial

git clone https://github.com/AnonimPython/bash.social.git bash.social
cd bash.social
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Запустить:

```bash
# с PostgreSQL:
BS_DATABASE_URL="postgresql+asyncpg://bs:bs@localhost:5432/bashsocial" make run

# или без PostgreSQL, на SQLite (Redis всё равно нужен):
./start.sh
```

`./start.sh` сам определит, что PostgreSQL не настроен, и переключится на
SQLite.

### Ubuntu / Debian / Kali

Kоманды те же.

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip redis-server postgresql postgresql-client
sudo systemctl enable --now redis-server
sudo systemctl enable --now postgresql

sudo -u postgres createuser -P bs      # ввести пароль bs
sudo -u postgres createdb -O bs bashsocial

git clone https://github.com/AnonimPython/bash.social.git bash.social
cd bash.social
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Запустить:

```bash
BS_DATABASE_URL="postgresql+asyncpg://bs:bs@localhost:5432/bashsocial" make run
# или ./start.sh — возьмёт SQLite, тогда postgres можно не ставить
```

### Arch Linux

```bash
sudo pacman -Syu
sudo pacman -S python python-pip redis postgresql
sudo systemctl enable --now redis

sudo mkdir -p /var/lib/postgres/data
sudo chown -R postgres:postgres /var/lib/postgres/data
sudo -u postgres initdb -D /var/lib/postgres/data
sudo systemctl enable --now postgresql

sudo -u postgres createuser -P bs      # ввести пароль bs
sudo -u postgres createdb -O bs bashsocial
```

Дальше так же (venv, `pip install -e ".[dev]"`) и запуск через
`BS_DATABASE_URL="postgresql+asyncpg://bs:bs@localhost:5432/bashsocial" make run`
или `./start.sh` для SQLite.

### Windows (нативный)

Сразу честно: **Redis официально не поддерживается на Windows**. Варианты, по
возрастанию удобства:

- **Рекомендуется: WSL2 + Docker** (см. путь Docker выше) — всё работает из коробки.
- Redis в WSL2: установить Ubuntu в WSL2 и выполнить команды раздела Ubuntu,
  а проект запускать оттуда же.
- Redis-совместимый [Memurai](https://www.memurai.com/) (замена Redis для
  Windows).
- Либо поднять **только Redis** в Docker, а проект запускать на Windows:

```powershell
docker run -d --name redis -p 6379:6379 redis:7
```

Дальше — Python и зависимости (PowerShell):

```powershell
winget install Python.Python.3.12

git clone https://github.com/AnonimPython/bash.social.git bash.social
cd bash.social
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

PostgreSQL (если нужен, а не SQLite): установить из
https://www.postgresql.org/download/windows/ и в ходе установки задать
пользователя/пароль/базу. Или обойтись SQLite:

```powershell
$env:BS_DATABASE_URL = "sqlite+aiosqlite:///./dev.db"
$env:BS_REDIS_URL = "redis://localhost:6379/0"
uvicorn app.main:app --port 8000
```

Самый простой путь на Windows всё же — Docker Desktop.

## Запуск на сервере (Linux + systemd)

Этот способ для VPS: Redis и PostgreSQL — системные сервисы, приложение —
юнит systemd. Пример для Ubuntu/Debian/Kali (для Arch замените `apt` на
`pacman` и имена сервисов при необходимости).

```bash
sudo apt update
sudo apt install -y git python3 python3-venv redis-server postgresql postgresql-client
sudo systemctl enable --now redis-server
sudo systemctl enable --now postgresql

sudo -u postgres createuser -P bs
sudo -u postgres createdb -O bs bashsocial

sudo git clone https://github.com/AnonimPython/bash.social.git /opt/bash.social
cd /opt/bash.social
sudo python3 -m venv .venv
sudo .venv/bin/pip install -e ".[dev]"
```

Создать `.env` с рабочими настройками (пароль БД и ключ шифрования —
обязательно свои!):

```bash
cd /opt/bash.social
sudo cp .env.example .env
sudo chown -R $USER .venv .env   # чтобы не трогать sudo при запуске
# отредактировать .env: BS_DATABASE_URL, BS_ENCRYPTION_KEY, BS_ALLOWED_ORIGINS
```

Создайте файл `/etc/systemd/system/bashsocial.service`:

```ini
[Unit]
Description=bash.social messenger terminal
After=network.target redis-server.service postgresql.service

[Service]
WorkingDirectory=/opt/bash.social
EnvironmentFile=/opt/bash.social/.env
ExecStart=/opt/bash.social/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=3
User=www-data
Group=www-data

[Install]
WantedBy=multi-user.target
```

Запустить и включить автозапуск:

```bash
sudo chown -R www-data:www-data /opt/bash.social
sudo systemctl daemon-reload
sudo systemctl enable --now bashsocial
sudo systemctl status bashsocial
```

### HTTPS (рекомендуется)

Приложение уже включает HSTS, когда запрос приходит по HTTPS, — поэтому
поставьте перед ним reverse-proxy с TLS. Простейший путь — Caddy:

```bash
sudo apt install -y caddy
```

Файл `/etc/caddy/Caddyfile`:

```
chat.example.com {
    reverse_proxy 127.0.0.1:8000
}
```

Caddy сам получит TLS-сертификат. Не забудьте в `.env` указать
`BS_ALLOWED_ORIGINS=chat.example.com`, чтобы WebSocket-подключения проходили
проверку Origin.

## Частые проблемы

| Симптом                                                                            | Причина и решение                                                                                                                                                                     |
| ----------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `порт 8000 уже занят`                                                       | Остановите другой процесс или запустите на другом порту:`uvicorn app.main:app --port 8001` / поменяйте `"8000:8000"` в compose         |
| `порт 5432 занят` (нативный запуск)                              | На хосте уже стоит PostgreSQL. Используйте его (создав базу) или смените порт в`BS_DATABASE_URL`                                             |
| Docker: контейнер`db` не стартует                                    | Порт 5433 на хосте занят — поменяйте левую часть`"5433:5432"` в compose                                                                                       |
| `ModuleNotFoundError: cryptography`                                                     | Зависимости не установлены:`pip install -e ".[dev]"`                                                                                                                       |
| Сообщения не расшифровываются после смены ключа | Ключ шифрования менять нельзя для уже сохранённых данных. Задайте`BS_ENCRYPTION_KEY` ДО первой отправки сообщений |
| WebSocket падает на чужом домене                                       | Укажите`BS_ALLOWED_ORIGINS=ваш-домен` в `.env`                                                                                                                                   |
| Нет соединения с Redis                                                      | Проверьте, что redis запущен и адрес верный (`redis-cli ping` → `PONG`)                                                                                          |
| `CliError: ... ещё есть заявка`                                            | Так и задумано: заявка в друзья одноразовая, см.`/requests`                                                                                                  |

## Чек-лист перед продакшеном

- [ ] Задан `BS_ENCRYPTION_KEY` (сгенерировать: `python -c "import secrets; print(secrets.token_urlsafe(48))"`).
- [ ] Свой надёжный пароль PostgreSQL вместо `bs` и обновлённый `BS_DATABASE_URL`.
- [ ] `BS_ALLOWED_ORIGINS` с вашим доменом.
- [ ] HTTPS через reverse-proxy (Caddy/Nginx) — HSTS включится автоматически.
- [ ] `make test` проходит.
- [ ] Резервные копии тома `pgdata` (или дампа базы).

## Конфигурация (файл `.env`)

Все настройки читаются из переменных окружения с префиксом **`BS_`**
(`app/config.py`). Скопируйте `.env.example` в `.env` и поменяйте нужное.

Самые важные переменные:

| Переменная   | По умолчанию                           | Что делает                                                                                                                                                                                |
| ---------------------- | ------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `BS_DATABASE_URL`    | `postgresql+asyncpg://bs:bs@db:5432/bashsocial` | подключение к БД (asyncpg для PostgreSQL, либо`sqlite+aiosqlite:///./dev.db`)                                                                                               |
| `BS_REDIS_URL`       | `redis://redis:6379/0`                          | подключение к Redis                                                                                                                                                                    |
| `BS_ENCRYPTION_KEY`  | пусто (dev-заглушка)                 | **обязателен в проде** — секрет шифрования сообщений; сгенерировать: `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `BS_ALLOWED_ORIGINS` | пусто (только свой хост)       | разрешённые Origin для WebSocket через запятую                                                                                                                           |
| `BS_MAX_SESSIONS`    | `5`                                             | максимум активных сессий на пользователя                                                                                                                       |
| `BS_SESSION_TTL`     | `2592000` (30 дней)                         | срок жизни сессии в секундах                                                                                                                                               |
| `BS_DEFAULT_LANG`    | `ru`                                            | язык интерфейса по умолчанию для новых аккаунтов и гостей (`ru` или `en`); каждый пользователь меняет через `/language` |
| `BS_DEFAULT_THEME`   | `kali`                                          | тема по умолчанию для новых аккаунтов (любое имя из `/theme ls`)                                                                  |
| `BS_REGISTER_ENABLED`| `true`                                          | `false` отключает регистрацию новых аккаунтов (`/register` отвечает «Регистрация временно отключена»)         |
| `BS_NICK_MIN` / `BS_NICK_MAX` | `5` / `15`                           | границы длины ника                                                                                                                                                                      |
| `BS_PASSWORD_MIN` / `BS_PASSWORD_MAX` | `8` / `128`                    | границы длины пароля                                                                                                                                                              |
| `BS_GROUP_NAME_MAX`  | `40`                                            | максимальная длина названия группы                                                                                                                                        |

Rate limits, лимиты ввода и пагинация настраиваются так же
(`BS_REGISTER_RATE`, `BS_MSG_RATE`, `BS_MAX_INPUT`, `BS_PAGE_SIZE` и т.д.).
Полный список с комментариями — в `.env.example`.

## Первые шаги в терминале

```
/register alice secret123   → создать аккаунт (вход автоматический)
/adduser bob                → отправить заявку в друзья
/requests                   → статус заявок · принять: /accept bob
/contact bob                → открыть личный чат
привет!                     → обычный текст — это сообщение в активном чате
/group create team          → создать группу
/theme matrix               → сменить тему терминала
/help                       → список команд
```

У каждой команды есть подсказка: `/команда help`.

## Команды (полный список)

Полный список всех команд (29), сгруппирован как в `/help`. Алиасы — более
короткие синонимы: работают оба написания.

### Аккаунт

| Команда                        | Алиасы  | Что делает                                                                                           |
| ------------------------------------- | ------------- | ------------------------------------------------------------------------------------------------------------- |
| `/register <ник> <пароль>` | —            | Создаёт аккаунт и сразу входит в систему.                                   |
| `/login <ник>`                   | —            | Начинает вход; дальше система запросит пароль.                         |
| `/password <пароль>`          | —            | Вводит пароль после`/login`. Не показывается в истории команд. |
| `/logout`                           | —            | Завершает сессию. Внутри чата недоступно — сначала`/leave`.      |
| `/whoami`                           | —            | Информация о твоём аккаунте.                                                          |
| `/whois <ник>`                   | `whoisuser` | Публичная информация о другом пользователе.                             |

### Поиск и друзья

| Команда               | Алиасы | Что делает                                                                                                  |
| ---------------------------- | ------------ | -------------------------------------------------------------------------------------------------------------------- |
| `/adduser <ник>`        | —           | Отправляет заявку в друзья; друзьями станете после её принятия. |
| `/accept <ник>`         | —           | Принимает входящую заявку в друзья.                                                    |
| `/reject <ник>`         | `deny`     | Отклоняет входящую заявку в друзья.                                                    |
| `/requests`                | `req`      | Показывает входящие и исходящие заявки в друзья.                            |
| `/deluser <ник>`        | —           | Удаляет пользователя из списка друзей.                                              |
| `/find <фрагмент>` | —           | Ищет пользователей по части ника (минимум 2 символа).                      |
| `/ls <раздел>`       | `list`     | Универсальный список:`user` · `my_users` · `groups` · `unread`.                        |

### Сообщения

| Команда        | Алиасы | Что делает                                                                                                                   |
| --------------------- | ------------ | ------------------------------------------------------------------------------------------------------------------------------------- |
| `/contact <ник>` | `open`     | Открывает личный чат и показывает его историю.                                                 |
| `/msg <текст>` | —           | Отправляет сообщение в текущий чат. Обычный текст без`/msg` тоже работает. |
| `/img <ссылка>` | —         | Скачивает картинку по ссылке, сжимает и отправляет в текущий чат. |
| `/table`         | —           | Отправляет таблицу: `/table Имя \| Возраст ; Аня \| 20`. Ячейки через `\|`, строки через `;`; ссылка в ячейке — `[link:https://...]`. |
| `/leave`            | —           | Выходит из текущего чата — личного или группового.                                          |
| `/clear_chat`       | `wipe`     | Удаляет все сообщения текущего чата; сам чат остаётся открытым.                  |

### Группы

| Команда                       | Алиасы | Что делает                                                                               |
| ------------------------------------ | ------------ | ------------------------------------------------------------------------------------------------- |
| `/mk_group <название>`     | —           | Создаёт группу и сразу открывает её чат.                         |
| `/group create <название>` | —           | Создаёт группу и показывает код-приглашение.                |
| `/group join <код>`             | —           | Вступает в группу по коду-приглашению.                            |
| `/group invite <ник>`           | —           | Приглашает друга (только создатель).                                |
| `/group members`                   | —           | Участники текущей группы.                                                   |
| `/group kick <ник>`             | —           | Исключает участника (создатель/админ).                            |
| `/group rename <название>` | —           | Переименовывает группу (только создатель).                    |
| `/group leave`                     | —           | Выходит из текущей группы.                                                  |
| `/group delete`                    | —           | Удаляет группу вместе со всей перепиской (создатель). |
| `/group <код>`                  | —           | Открывает группу по коду.                                                    |

### Безопасность

| Команда        | Алиасы | Что делает                                                                                                 |
| --------------------- | ------------ | ------------------------------------------------------------------------------------------------------------------- |
| `/delete_account`   | —           | Удаляет аккаунт навсегда (подтверждение`/y` или `/n`).                    |
| `/block <ник>`   | `ban`      | Блокирует пользователя (подтверждение`/y`). Можно из чата с ним. |
| `/unblock <ник>` | `unban`    | Разблокирует пользователя. Можно из чата с ним.                              |
| `/security`         | `sec`      | Состояние безопасности аккаунта: шифрование, сессии, язык.         |

### Настройки и тема

| Команда                                  | Алиасы | Что делает                                                                                                   |
| ----------------------------------------------- | ------------ | --------------------------------------------------------------------------------------------------------------------- |
| `/settings`                                   | —           | Показывает все настройки.                                                                       |
| `/settings set <ключ> <значение>` | —           | Меняет`allow_messages` · `allow_invites` · `lang` · `notifications`.                                 |
| `/settings security`                          | —           | Детали безопасности аккаунта.                                                               |
| `/theme [тема]`                           | —           | Меняет тему терминала;`/theme ls` — список всех тем.                               |
| `/language [язык]`                        | `lang`     | Меняет язык интерфейса; без аргумента показывает список языков. |

### Система

| Команда             | Алиасы | Что делает                                                                      |
| -------------------------- | ------------ | ---------------------------------------------------------------------------------------- |
| `/help [команда]` | —           | Список всех команд или справка по одной команде. |
| `/clear`                 | `cls`      | Очищает экран терминала.                                            |
| `/history`               | —           | Показывает последние введённые команды (до 20).     |

Вспомогательные команды: `/y` / `/n` подтверждают или отменяют ожидающее
действие (`/block`, `/delete_account`). Обычный текст (строка без `/`)
отправляется как сообщение в активный чат. Подробности любой команды: `/help <команда>`.

## Безопасность

- Пароли — Argon2 (`app/security/crypto.py`).
- Сессии — непрозрачные токены в Redis с TTL и лимитом на пользователя.
- Пароль не может содержать ник.
- Rate limits на регистрацию, вход, пароль, команды, сообщения и подключения
  WebSocket.
- Security-заголовки на каждом ответе: CSP, X-Frame-Options: DENY,
  Referrer-Policy и другие.
- Текст чата санитизируется; история команд не хранит секреты и содержимое чата.

## Тесты

```bash
make test        # = python -m pytest -q
```

Каждый push и pull request проверяет GitHub Actions
([`.github/workflows/ci.yml`](.github/workflows/ci.yml)): прогоняется весь
набор тестов на Python 3.11 и 3.12, плюс `node --check` для синтаксиса JS.
Тесты работают в памяти (SQLite + fake Redis), поэтому внешние сервисы для
CI не нужны. После пуша на GitHub добавь бейдж на страницу репозитория:
`![CI](https://github.com/AnonimPython/bash.social/actions/workflows/ci.yml/badge.svg)`

## Структура проекта

```
app/
  api/       HTTP и WebSocket точки входа
  cli/       парсер, реестр команд, диспетчер, обработчики команд
  services/  бизнес-логика: auth, session, users, friendship, chat, groups, settings
  security/  crypto, заголовки HTTP, санитизация, защита WebSocket
  models/    SQLAlchemy: User, Friendship, Group, GroupMember, Message, Block
  static/    index.html, css, js (клиент терминала)
  tests/     автотесты
  config.py  настройки (префикс BS_)
```

Подробный разбор каждого файла — в
[ABOUT_PROJECT_RU.md](ABOUT_PROJECT_RU.md) /
[ABOUT_PROJECT_ENG.md](ABOUT_PROJECT_ENG.md).
