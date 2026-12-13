
#* Application settings read from BS_* environment variables.
#/ Настройки приложения из переменных окружения BS_*.

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


#* Central configuration. Reads env vars prefixed with BS_ or a .env file.
#/ Центральная конфигурация. Читает переменные окружения с префиксом BS_ или файл .env.
class Settings(BaseSettings):

    model_config = SettingsConfigDict(env_prefix="BS_", env_file=".env", extra="ignore")

    app_name: str = "bash.social"

    database_url: str = "postgresql+asyncpg://bs:bs@db:5432/bashsocial"

    redis_url: str = "redis://redis:6379/0"

    session_ttl: int = 30 * 24 * 3600


    #* Rate limiting buckets (attempts per window, window in seconds).
    #/ Лимиты на действия (попыток за окно, окно в секундах).

    register_rate: int = 3
    register_window: int = 3600

    login_rate: int = 5
    login_window: int = 60

    password_rate: int = 5
    password_window: int = 300

    msg_rate: int = 60
    msg_window: int = 60

    cmd_rate: int = 180
    cmd_window: int = 60

    max_input: int = 2000
    max_msg: int = 2000

    page_size: int = 40
    hist_len: int = 20

    #* Image messages (/img): disk cache and compression limits.
    #/ Картинки (/img): дисковый кэш и лимиты сжатия.
    media_dir: str = "media"
    image_max_bytes: int = 8 * 1024 * 1024
    image_max_side: int = 1280
    image_quality: int = 85

    #* Table messages (/table): small grids of text and links.
    #/ Таблицы (/table): небольшие сетки из текста и ссылок.
    table_max_cols: int = 8
    table_max_rows: int = 15
    table_cell_max: int = 60
    table_link_max: int = 512

    #* Session and transport hardening.
    #/ Ужесточение сессий и транспорта.
    max_sessions: int = 5
    max_ws_message: int = 8192

    #* WebSocket connection attempts per IP (window in seconds).
    #/ Попыток подключения к вебсокету с одного IP (окно в секундах).
    ws_rate: int = 120
    ws_window: int = 60

    #* Comma-separated allowed WS origins; empty = same-origin only.
    #/ Разрешённые WS-ориджины через запятую; пусто = только тот же origin.
    allowed_origins: str = ""

    #* Encryption secret for messages at rest (Fernet). Derive from BS_ENCRYPTION_KEY.
    #/ Секрет для шифрования сообщений в БД (Fernet). Производная от BS_ENCRYPTION_KEY.
    encryption_key: str = ""

    #* TTL for pending confirmations (e.g. /delete_account) in seconds.
    #/ TTL ожидающего подтверждения (например /delete_account) в секундах.
    confirm_ttl: int = 60


    #* Default UI language for new accounts and guests ("ru" or "en").
    #/ Язык интерфейса по умолчанию для новых аккаунтов и гостей ("ru" или "en").
    default_lang: str = "ru"

    #* Default theme for new accounts (any name from /theme ls).
    #/ Тема по умолчанию для новых аккаунтов (любое имя из /theme ls).
    default_theme: str = "kali"

    #* Whether new registrations are allowed at all.
    #/ Разрешена ли регистрация новых аккаунтов.
    register_enabled: bool = True

    #* Nick length bounds (validators.py builds its regex from these).
    #/ Границы длины ника (валидаторы строят regex из этих значений).
    nick_min: int = 5
    nick_max: int = 15

    #* Password length bounds.
    #/ Границы длины пароля.
    password_min: int = 8
    password_max: int = 128

    #* Max group name length.
    #/ Максимальная длина названия группы.
    group_name_max: int = 40


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
