
#* Tests for the new feature batch: clear_chat, blocks, language list,
#* markdown flag, random greeting and online status in the friend list.
#/ Тесты новой пачки фич: clear_chat, блокировки, список языков,
#/ флаг маркдауна, случайное приветствие и онлайн-статус в списке друзей.

from app.cli.commands.auth import _RU_GREETINGS
from app.tests.test_terminal import run, texts


#* ---------------------------------------------------------------
#* /settings notifications off disables realtime message notifications
#* ---------------------------------------------------------------
#* /settings notifications off отключает живые уведомления о сообщениях.
async def test_notifications_setting_toggle(env):
    make_ctx, _, _ = env
    ctx = make_ctx(ip="10.0.0.1")
    await run(ctx, "/register alexxx secret123")

    result = await run(ctx, "/settings")
    assert "notifications = on" in texts(result["lines"])

    result = await run(ctx, "/settings set notifications off")
    assert "обновлена" in texts(result["lines"])
    assert result["notifications"] is False

    result = await run(ctx, "/settings")
    assert "notifications = off" in texts(result["lines"])

    result = await run(ctx, "/settings set notifications yes")
    assert result["notifications"] is True

    result = await run(ctx, "/settings set notifications maybe")
    assert "Значение notifications" in texts(result["lines"])


#* ---------------------------------------------------------------
#* /mk_group prints the invite code right away
#* ---------------------------------------------------------------
#* /mk_group сразу печатает код приглашения.
async def test_mk_group_shows_code(env):
    import re

    make_ctx, _, _ = env
    ctx = make_ctx(ip="10.0.0.1")
    await run(ctx, "/register alexxx secret123")

    result = await run(ctx, "/mk_group Team")
    flat = texts(result["lines"])
    assert "Код группы" in flat
    match = re.search(r"([0-9a-z]{6})", flat)
    assert match is not None


#* ---------------------------------------------------------------
#* /clear_chat wipes the history but the chat stays open and usable
#* ---------------------------------------------------------------
#* /clear_chat стирает историю, но чат остаётся открытым и рабочим.
async def test_clear_chat_keeps_chat_usable(env):
    make_ctx, _, _ = env
    alex = make_ctx(ip="10.0.0.1")
    bob = make_ctx(ip="10.0.0.2")

    await run(alex, "/register alexxx secret123")
    await run(bob, "/register bobbbb secret456")
    await run(alex, "/adduser bobbbb")
    await run(bob, "/accept alexxx")
    await run(bob, "/contact alexxx")
    await run(bob, "/msg секрет один")
    await run(bob, "/msg секрет два")

    result = await run(bob, "/clear_chat")
    assert "очищена" in texts(result["lines"])

    result = await run(bob, "/contact alexxx")
    assert "переписка (0)" in texts(result["lines"])
    assert "секрет" not in texts(result["lines"])

    result = await run(bob, "/msg после очистки")
    assert "после очистки" in texts(result["lines"])

    result = await run(bob, "/contact alexxx")
    assert "переписка (1)" in texts(result["lines"])
    assert "после очистки" in texts(result["lines"])


#* ---------------------------------------------------------------
#* /block asks for /y; /n cancels it, /y applies it
#* ---------------------------------------------------------------
#* /block просит /y; /n отменяет, /y применяет блокировку.
async def test_block_flow_with_confirmation(env):
    make_ctx, _, _ = env
    alex = make_ctx(ip="10.0.0.1")
    bob = make_ctx(ip="10.0.0.2")

    await run(alex, "/register alexxx secret123")
    await run(bob, "/register bobbbb secret456")
    await run(alex, "/adduser bobbbb")
    await run(bob, "/accept alexxx")

    result = await run(alex, "/block bobbbb")
    assert "Заблокировать" in texts(result["lines"])

    result = await run(alex, "/n")
    assert "отменена" in texts(result["lines"])
    result = await run(bob, "/contact alexxx")
    assert result["chat"]["ref"] == "1:2"

    await run(alex, "/block bobbbb")
    result = await run(alex, "/y")
    assert "заблокирован" in texts(result["lines"])

    result = await run(bob, "/contact alexxx")
    assert "заблокировал" in texts(result["lines"])

    result = await run(alex, "/contact bobbbb")
    assert "Ты заблокировал" in texts(result["lines"])


#* ---------------------------------------------------------------
#* /unblock needs no confirmation and restores messaging
#* ---------------------------------------------------------------
#* /unblock не требует подтверждения и возвращает переписку.
async def test_unblock_restores_messaging(env):
    make_ctx, _, _ = env
    alex = make_ctx(ip="10.0.0.1")
    bob = make_ctx(ip="10.0.0.2")

    await run(alex, "/register alexxx secret123")
    await run(bob, "/register bobbbb secret456")
    await run(alex, "/adduser bobbbb")
    await run(bob, "/accept alexxx")
    await run(alex, "/block bobbbb")
    await run(alex, "/y")

    result = await run(alex, "/unblock bobbbb")
    assert "разблокирован" in texts(result["lines"])

    result = await run(bob, "/contact alexxx")
    assert result["chat"]["ref"] == "1:2"
    result = await run(bob, "/msg снова на связи")
    assert "снова на связи" in texts(result["lines"])


#* ---------------------------------------------------------------
#* /language without args lists languages; a name or code switches it
#* ---------------------------------------------------------------
#* /language без аргументов показывает список; имя или код переключает язык.
async def test_language_lists_and_switches(env):
    make_ctx, _, _ = env
    ctx = make_ctx(ip="10.0.0.1")
    await run(ctx, "/register alexxx secret123")

    result = await run(ctx, "/language")
    assert "Доступные языки" in texts(result["lines"])
    assert "Русский" in texts(result["lines"])
    assert "English" in texts(result["lines"])

    result = await run(ctx, "/language English")
    assert result["lang"] == "en"
    assert "Interface language: English" in texts(result["lines"])
    assert "UI language: Russian" in texts(result["lines"])

    result = await run(ctx, "/language русский")
    assert result["lang"] == "ru"

    result = await run(ctx, "/language klingon")
    assert "Такого языка нет" in texts(result["lines"])


#* ---------------------------------------------------------------
#* Switching to English translates every command, not just /language
#* ---------------------------------------------------------------
#* Переход на английский переводит все команды, а не только /language.
async def test_en_translates_command_output(env):
    make_ctx, _, _ = env
    ctx = make_ctx(ip="10.0.0.1")
    await run(ctx, "/register alexxx secret123")
    await run(ctx, "/language English")

    result = await run(ctx, "/settings")
    assert "SETTINGS" in texts(result["lines"])
    assert "who can message you" in texts(result["lines"])

    result = await run(ctx, "/whoami")
    assert "PROFILE" in texts(result["lines"])
    assert "nick:" in texts(result["lines"])

    result = await run(ctx, "/theme")
    assert "Current theme:" in texts(result["lines"])

    result = await run(ctx, "/theme vim")
    assert "Theme updated:" in texts(result["lines"])


#* ---------------------------------------------------------------
#* In English mode user content (messages, nicks) stays untouched
#* ---------------------------------------------------------------
#* В английском режиме пользовательский контент (сообщения, ники) не меняется.
async def test_en_keeps_user_content_in_russian(env):
    make_ctx, _, _ = env
    alex = make_ctx(ip="10.0.0.1")
    bob = make_ctx(ip="10.0.0.2")

    await run(alex, "/register alexxx secret123")
    await run(bob, "/register bobbbb secret456")
    await run(alex, "/adduser bobbbb")
    await run(bob, "/accept alexxx")
    await run(alex, "/language English")
    await run(alex, "/contact bobbbb")
    await run(alex, "/msg сообщение на русском")

    result = await run(alex, "/contact bobbbb")
    flat = texts(result["lines"])
    assert "сообщение на русском" in flat
    assert "chat" in flat
    assert "переписка" not in flat


#* ---------------------------------------------------------------
#* A random one-line greeting appears after register and login
#* ---------------------------------------------------------------
#* Случайное приветствие в одну строку показывается после входа.
async def test_random_greeting_after_register(env):
    make_ctx, _, _ = env
    ctx = make_ctx(ip="10.0.0.1")

    result = await run(ctx, "/register alexxx secret123")
    assert any(g in texts(result["lines"]) for g in _RU_GREETINGS)


#* ---------------------------------------------------------------
#* Friend list shows an explicit online/offline status column
#* ---------------------------------------------------------------
#* Список друзей показывает явный столбец онлайн/офлайн.
async def test_friends_list_shows_online_status(env):
    make_ctx, redis, _ = env
    alex = make_ctx(ip="10.0.0.1")
    bob = make_ctx(ip="10.0.0.2")
    carol = make_ctx(ip="10.0.0.3")

    await run(alex, "/register alexxx secret123")
    await run(bob, "/register bobbbb secret456")
    await run(carol, "/register carolb secret789")
    await run(alex, "/adduser bobbbb")
    await run(bob, "/accept alexxx")
    await run(alex, "/adduser carolb")
    await run(carol, "/accept alexxx")

    await redis.sadd("presence:online", "2")

    result = await run(alex, "/ls my_users")
    flat = texts(result["lines"])
    assert "bobbbb" in flat
    assert "carolb" in flat
    assert "онлайн" in flat
    assert "офлайн" in flat
