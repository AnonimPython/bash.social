
#* Realtime notice tests.
#/ Тесты живых уведомлений.

from app.tests.test_terminal import run, texts


#* ---------------------------------------------------------------
#* Friend request: target gets a live notice, requester gets accept notice
#* ---------------------------------------------------------------
async def test_friend_request_notice_and_accept(env):
    make_ctx, _, manager = env
    alex = make_ctx(ip="10.0.0.1")
    bob = make_ctx(ip="10.0.0.2")

    await run(alex, "/register alexxx secret123")
    await run(bob, "/register bobbbb secret456")

    await run(alex, "/adduser bobbbb")

    notices_to_bob = [
        payload
        for kind, uid, payload in manager.sent
        if kind == "user" and uid == 2 and payload.get("type") == "notice"
    ]
    assert notices_to_bob == [
        {"type": "notice", "kind": "friend_request", "from": "alexxx"}
    ]

    result = await run(bob, "/accept alexxx")
    assert "друг" in texts(result["lines"])

    notices_to_alex = [
        payload
        for kind, uid, payload in manager.sent
        if kind == "user" and uid == 1 and payload.get("type") == "notice"
    ]
    assert {"type": "notice", "kind": "friend_accept", "from": "bobbbb"} in notices_to_alex


#* ---------------------------------------------------------------
#* Rejecting: requester gets a decline notice, no friendship is formed
#* ---------------------------------------------------------------
async def test_friend_reject_notice(env):
    make_ctx, _, manager = env
    alex = make_ctx(ip="10.0.0.1")
    bob = make_ctx(ip="10.0.0.2")

    await run(alex, "/register alexxx secret123")
    await run(bob, "/register bobbbb secret456")

    await run(alex, "/adduser bobbbb")

    result = await run(bob, "/reject alexxx")
    assert "отклонена" in texts(result["lines"])

    notices_to_alex = [
        payload
        for kind, uid, payload in manager.sent
        if kind == "user" and uid == 1 and payload.get("type") == "notice"
    ]
    assert {"type": "notice", "kind": "friend_reject", "from": "bobbbb"} in notices_to_alex

    result = await run(alex, "/requests")
    assert "Входящих заявок нет" in texts(result["lines"]) or "Исходящих заявок нет" in texts(result["lines"])


#* ---------------------------------------------------------------
#* Leaving a DM: the other side gets a notice
#* ---------------------------------------------------------------
async def test_dm_leave_notifies_peer(env):
    make_ctx, _, manager = env
    alex = make_ctx(ip="10.0.0.1")
    bob = make_ctx(ip="10.0.0.2")

    await run(alex, "/register alexxx secret123")
    await run(bob, "/register bobbbb secret456")
    await run(alex, "/adduser bobbbb")
    await run(bob, "/accept alexxx")
    await run(bob, "/contact alexxx")

    result = await run(bob, "/leave")
    assert "вышел из чата" in texts(result["lines"])

    notices = [
        payload
        for kind, uid, payload in manager.sent
        if kind == "user" and payload.get("type") == "notice"
    ]
    assert {"type": "notice", "kind": "leave", "from": "bobbbb"} in notices


#* ---------------------------------------------------------------
#* Leaving a group: remaining members get a notice
#* ---------------------------------------------------------------
async def test_group_leave_notifies_members(env):
    make_ctx, _, manager = env
    alex = make_ctx(ip="10.0.0.1")
    bob = make_ctx(ip="10.0.0.2")

    await run(alex, "/register alexxx secret123")
    await run(bob, "/register bobbbb secret456")
    await run(alex, "/mk_group Team")
    await run(bob, "/group join " + await group_slug(alex))

    result = await run(bob, "/leave")
    assert "вышел из чата" in texts(result["lines"])

    leaves = [
        payload
        for kind, ids, _, payload in manager.sent
        if kind == "group" and payload.get("type") == "notice"
    ]
    assert any(p.get("kind") == "leave" and p.get("from") == "bobbbb" for p in leaves)


#* Helper: the slug of the first group visible to the given user.
#/ Хелпер: код первой группы, видимой данному пользователю.
async def group_slug(ctx):
    import re

    from app.tests.test_terminal import run as dispatch

    listing = await dispatch(ctx, "/ls groups")
    match = re.search(r"\[([0-9a-z]{6})\]", texts(listing["lines"]))
    assert match, "группа не найдена в /ls groups"
    return match.group(1)
