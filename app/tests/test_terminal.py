
#* Terminal command flow tests.
#/ Тесты потока команд терминала.

import re

from app.cli.dispatcher import dispatch


async def run(ctx, raw):
    return await dispatch(ctx, raw)


def texts(lines):
    out = []
    for item in lines:
        if "text" in item:
            out.append(item["text"])
        if "seg" in item:
            spans = item["seg"]
            if len(spans) == 1 and isinstance(spans[0], list):
                spans = spans[0]
            for span in spans:
                out.append(span["text"])
    return " ".join(" ".join(out).split())


async def test_register_creates_session(env):
    make_ctx, _, _ = env
    ctx = make_ctx(ip="10.0.0.1")

    result = await run(ctx, "/register alexxx secret123")

    assert result["session"]["token"]
    assert ctx.user is not None
    assert ctx.user.nick == "alexxx"
    assert result["prompt"].startswith("alexxx@bash.social")


async def test_register_invalid_nick(env):
    make_ctx, _, _ = env
    ctx = make_ctx(ip="10.0.0.1")

    result = await run(ctx, "/register ab 12345678")

    assert "Некорректный ник" in texts(result["lines"])
    assert ctx.user is None


async def test_register_duplicate_nick(env):
    make_ctx, _, _ = env
    first = make_ctx(ip="10.0.0.1")
    second = make_ctx(ip="10.0.0.2")

    await run(first, "/register alexxx secret123")
    result = await run(second, "/register alexxx otherpass")

    assert "уже занят" in texts(result["lines"])
    assert ctx_second_guest(second)


def ctx_second_guest(ctx):
    return ctx.user is None


async def test_register_missing_args_shows_usage(env):
    make_ctx, _, _ = env
    ctx = make_ctx(ip="10.0.0.1")

    result = await run(ctx, "/register")

    assert "Не хватает аргументов" in texts(result["lines"])
    assert "Использование: /register" in texts(result["lines"])


async def test_login_password_flow(env):
    make_ctx, _, _ = env
    first = make_ctx(ip="10.0.0.1")
    await run(first, "/register alexxx secret123")

    second = make_ctx(ip="10.0.0.2")
    result = await run(second, "/login alexxx")
    assert "пароль" in texts(result["lines"]).lower()

    result = await run(second, "/password wrongpass")
    assert "неверный пароль" in texts(result["lines"]).lower()

    result = await run(second, "/password secret123")
    assert result["session"]["token"]
    assert result["me"]["nick"] == "alexxx"


async def test_password_without_pending_login(env):
    make_ctx, _, _ = env
    ctx = make_ctx(ip="10.0.0.3")

    result = await run(ctx, "/password whatever")

    assert "нет ожидающего входа" in texts(result["lines"]).lower()


async def test_unknown_command(env):
    make_ctx, _, _ = env
    ctx = make_ctx(ip="10.0.0.1")

    result = await run(ctx, "/blah args")

    assert "не найдена" in texts(result["lines"])
    assert "/help" in texts(result["lines"])


async def test_help_lists_commands(env):
    make_ctx, _, _ = env
    ctx = make_ctx(ip="10.0.0.1")

    result = await run(ctx, "/help")

    assert "/register" in texts(result["lines"])
    assert "/contact" in texts(result["lines"])
    assert "/msg" in texts(result["lines"])


async def test_plain_text_requires_login(env):
    make_ctx, _, _ = env
    ctx = make_ctx(ip="10.0.0.1")

    result = await run(ctx, "привет мир")

    assert "войди" in texts(result["lines"])


async def test_msg_requires_open_chat(env):
    make_ctx, _, _ = env
    ctx = make_ctx(ip="10.0.0.1")
    await run(ctx, "/register alexxx secret123")

    result = await run(ctx, "/msg привет")

    assert "не в чате" in texts(result["lines"])


async def test_add_friend_and_dm(env):
    make_ctx, _, manager = env
    alex = make_ctx(ip="10.0.0.1")
    bob = make_ctx(ip="10.0.0.2")

    await run(alex, "/register alexxx secret123")
    await run(bob, "/register bobbbb secret456")

    result = await run(alex, "/adduser bobbbb")
    assert "заявка" in texts(result["lines"]).lower()

    result = await run(bob, "/accept alexxx")
    assert "друг" in texts(result["lines"])

    result = await run(bob, "/contact alexxx")
    assert result["chat"]["ref"] == "1:2"
    assert result["chat"]["name"] == "alexxx"

    result = await run(bob, "/msg Привет, Алекс")
    assert any("Привет" in t for t in texts(result["lines"]).split())

    result = await run(bob, "второе сообщение")
    assert "второе сообщение" in texts(result["lines"])

    pushed = [
        payload
        for kind, uid, payload in manager.sent
        if kind == "user" and uid == 1 and payload.get("type") == "msg"
    ]
    assert len(pushed) == 2

    result = await run(alex, "/whoami")
    assert "непрочитанных: 2" in texts(result["lines"])

    await run(alex, "/contact bobbbb")
    result = await run(alex, "/ls unread")
    assert "непрочитанных сообщений нет" in texts(result["lines"]).lower()


async def test_contact_respects_message_policy(env):
    make_ctx, _, _ = env
    alex = make_ctx(ip="10.0.0.1")
    carol = make_ctx(ip="10.0.0.3")

    await run(alex, "/register alexxx secret123")
    await run(carol, "/register carolb secret789")

    result = await run(carol, "/contact alexxx")
    assert "только друзьям" in texts(result["lines"])

    await run(alex, "/settings set allow_messages everyone")

    result = await run(carol, "/contact alexxx")
    assert result["chat"]["ref"] == "1:2"


async def test_logout_blocked_inside_chat(env):
    make_ctx, _, _ = env
    alex = make_ctx(ip="10.0.0.1")
    bob = make_ctx(ip="10.0.0.2")

    await run(alex, "/register alexxx secret123")
    await run(bob, "/register bobbbb secret456")
    await run(alex, "/adduser bobbbb")
    await run(bob, "/accept alexxx")
    await run(alex, "/contact bobbbb")

    result = await run(alex, "/logout")
    assert "нельзя выйти" in texts(result["lines"]).lower()

    result = await run(alex, "/leave")
    result = await run(alex, "/logout")
    assert result.get("logout") is True


async def test_group_lifecycle(env):
    make_ctx, _, manager = env
    alex = make_ctx(ip="10.0.0.1")
    bob = make_ctx(ip="10.0.0.2")
    carol = make_ctx(ip="10.0.0.3")

    await run(alex, "/register alexxx secret123")
    await run(bob, "/register bobbbb secret456")
    await run(carol, "/register carolb secret789")

    result = await run(alex, "/mk_group Team Alpha")
    assert result["chat"]["kind"] == "group"

    listing = await run(alex, "/ls groups")
    match = re.search(r"\[([0-9a-z]{6})\]", texts(listing["lines"]))
    slug = match.group(1)

    result = await run(bob, f"/group join {slug}")
    assert result["chat"]["kind"] == "group"

    result = await run(bob, "/msg привет, группа")
    assert "привет, группа" in texts(result["lines"])

    group_pushes = [payload for kind, ids, _, payload in manager.sent if kind == "group"]
    assert group_pushes

    await run(alex, f"/group {slug}")
    result = await run(alex, "/group members")
    assert "alexxx" in texts(result["lines"])
    assert "bobbbb" in texts(result["lines"])

    result = await run(alex, "/group kick bobbbb")
    assert "исключён" in texts(result["lines"])

    await run(carol, "/settings set allow_invites off")
    result = await run(alex, "/group invite carolb")
    assert "запретил приглашения" in texts(result["lines"])


async def test_settings_get_set(env):
    make_ctx, _, _ = env
    ctx = make_ctx(ip="10.0.0.1")
    await run(ctx, "/register alexxx secret123")

    result = await run(ctx, "/settings")
    assert "allow_messages" in texts(result["lines"])

    result = await run(ctx, "/settings set allow_messages everyone")
    assert "обновлена" in texts(result["lines"])

    result = await run(ctx, "/settings set allow_invites off")
    assert "обновлена" in texts(result["lines"])

    result = await run(ctx, "/settings set bogus_key x")
    assert "Неизвестная настройка" in texts(result["lines"])


async def test_theme_set_and_unknown(env):
    make_ctx, _, _ = env
    ctx = make_ctx(ip="10.0.0.1")
    await run(ctx, "/register alexxx secret123")

    result = await run(ctx, "/theme green")
    assert result["theme"] == "green"
    assert "обновлена" in texts(result["lines"])

    result = await run(ctx, "/theme nope")
    assert "нет" in texts(result["lines"])

    result = await run(ctx, "/theme list")
    assert "crt" in texts(result["lines"])
