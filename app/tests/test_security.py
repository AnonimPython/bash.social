
#* Security and hardening tests.
#/ Тесты безопасности и защитных заголовков.

from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.testclient import TestClient

from app.security.middleware import SecurityHeadersMiddleware
from app.security.websocket import origin_is_allowed, payload_too_big
from app.tests.test_terminal import run, texts


#* ---------------------------------------------------------------
#* Password policy
#* ---------------------------------------------------------------
async def test_register_rejects_nick_in_password(env):
    make_ctx, _, _ = env
    ctx = make_ctx(ip="10.0.0.1")

    result = await run(ctx, "/register alexxx alexxxsecret")

    assert "не должен содержать ник" in texts(result["lines"])
    assert ctx.user is None


#* ---------------------------------------------------------------
#* Session cap: at most max_sessions active per user
#* ---------------------------------------------------------------
async def test_session_cap_trims_old_sessions(env):
    make_ctx, redis, _ = env
    first = make_ctx(ip="10.0.0.1")
    await run(first, "/register alexxx secret123")
    first_token = first.token

    for i in range(2, 8):
        ctx = make_ctx(ip=f"10.0.0.{i}")
        await run(ctx, "/login alexxx")
        await run(ctx, "/password secret123")

    assert await redis.llen("user_sess:1") == 5
    assert await redis.get("sess:" + first_token) is None


#* ---------------------------------------------------------------
#* Server history: secrets and chat text must never be recorded
#* ---------------------------------------------------------------
async def test_history_skips_plain_text_and_secrets(env):
    make_ctx, redis, _ = env
    ctx = make_ctx(ip="10.0.0.1")
    await run(ctx, "/register alexxx secret123")

    await run(ctx, "/help")
    await run(ctx, "обычный текст")
    await run(ctx, "/theme green")
    await run(ctx, "/password whatever")

    hist = await redis.lrange("hist:1", 0, -1)
    assert "/theme green" in hist
    assert "/help" in hist
    assert "обычный текст" not in hist
    assert "/password whatever" not in hist
    assert len(hist) == 2


#* ---------------------------------------------------------------
#* Chat input: control characters are stripped server-side
#* ---------------------------------------------------------------
async def test_dm_text_is_sanitized(env):
    make_ctx, _, _ = env
    alex = make_ctx(ip="10.0.0.1")
    bob = make_ctx(ip="10.0.0.2")

    await run(alex, "/register alexxx secret123")
    await run(bob, "/register bobbbb secret456")
    await run(alex, "/adduser bobbbb")
    await run(bob, "/accept alexxx")
    await run(bob, "/contact alexxx")

    result = await run(bob, "/msg привет\x1b[31mкрасный\x00")
    assert "привет" in texts(result["lines"])
    assert "\x1b" not in texts(result["lines"])
    assert "\x00" not in texts(result["lines"])

    result = await run(bob, "ещё\x1b одно")
    assert "\x1b" not in texts(result["lines"])


#* ---------------------------------------------------------------
#* HTTP hardening: security headers land on every response
#* ---------------------------------------------------------------
def _app_with_middleware():
    async def ping(request):
        return JSONResponse({"ok": True})

    app = Starlette(routes=[Route("/", ping)])
    app.add_middleware(SecurityHeadersMiddleware)
    return app


def test_security_headers_on_every_response():
    with TestClient(_app_with_middleware()) as client:
        response = client.get("/")

    assert response.headers["Content-Security-Policy"].startswith("default-src 'self'")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"


#* ---------------------------------------------------------------
#* WebSocket guards: origin validation and payload size
#* ---------------------------------------------------------------
class _FakeWS:
    def __init__(self, headers):
        self.headers = headers


def test_origin_same_host_allowed():
    ws = _FakeWS({"origin": "http://localhost:8000", "host": "localhost:8000"})
    assert origin_is_allowed(ws)


def test_origin_foreign_rejected():
    ws = _FakeWS({"origin": "http://evil.example", "host": "localhost:8000"})
    assert not origin_is_allowed(ws)


def test_origin_missing_allowed():
    ws = _FakeWS({})
    assert origin_is_allowed(ws)


def test_payload_size_guard():
    assert payload_too_big("a" * 9000, 8192)
    assert not payload_too_big("a" * 100, 8192)
