
#* Tests for the /img command and image compression pipeline.
#/ Тесты команды /img и пайплайна сжатия картинок.

import io

import pytest
from PIL import Image

from app.exceptions import CliError
from app.services import image_service
from app.tests.test_terminal import run, texts


def _png_bytes(width=2000, height=1500) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (width, height), (200, 30, 30)).save(buffer, "PNG")
    return buffer.getvalue()


async def _open_chat(env):
    make_ctx, _, _ = env
    first = make_ctx(ip="10.0.0.1")
    second = make_ctx(ip="10.0.0.2")
    await run(first, "/register alexxx secret123")
    await run(second, "/register bobby1 secret123")
    await run(first, "/adduser bobby1")
    await run(second, "/accept alexxx")
    await run(first, "/contact bobby1")
    return first, second


async def test_img_sends_compressed_jpeg(env, monkeypatch, tmp_path):
    first, _ = await _open_chat(env)

    monkeypatch.setattr(image_service.settings, "media_dir", str(tmp_path))

    async def fake_download(url):
        return _png_bytes()

    monkeypatch.setattr(image_service, "_download", fake_download)

    result = await run(first, "/img https://example.com/pic.png")
    flat = texts(result["lines"])

    assert "[img] /media/" in flat
    files = list(tmp_path.glob("*.jpg"))
    assert len(files) == 1
    with Image.open(files[0]) as out:
        assert out.format == "JPEG"
        assert max(out.size) <= image_service.settings.image_max_side


async def test_img_rejects_non_image(env, monkeypatch, tmp_path):
    first, _ = await _open_chat(env)
    monkeypatch.setattr(image_service.settings, "media_dir", str(tmp_path))

    async def fake_download(url):
        return b"definitely not an image"

    monkeypatch.setattr(image_service, "_download", fake_download)

    result = await run(first, "/img https://example.com/file.png")
    assert "не похоже на картинку" in texts(result["lines"])
    assert not list(tmp_path.glob("*.jpg"))


async def test_img_blocks_private_hosts(env, tmp_path, monkeypatch):
    monkeypatch.setattr(image_service.settings, "media_dir", str(tmp_path))
    with pytest.raises(CliError):
        await image_service.fetch_and_cache("http://127.0.0.1/pic.png")


async def test_img_requires_open_chat(env):
    make_ctx, _, _ = env
    ctx = make_ctx(ip="10.0.0.1")
    await run(ctx, "/register alexxx secret123")

    result = await run(ctx, "/img https://example.com/pic.png")
    assert "Ты не в чате" in texts(result["lines"])
