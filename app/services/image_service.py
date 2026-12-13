
#* Image messages: download, compress and cache on disk.
#/ Картинки в сообщениях: скачивание, сжатие и кэш на диске.

import asyncio
import hashlib
import io
import ipaddress
import socket
from pathlib import Path
from urllib.parse import urlparse

import httpx
from PIL import Image, ImageOps, UnidentifiedImageError

from app.config import settings
from app.exceptions import CliError

#* Marker stored inside the (encrypted) message text. The client recognises
#* it and renders an <img> instead of text. Only local /media paths match.
#/ Маркер внутри (зашифрованного) текста сообщения. Клиент распознаёт его
#/ и рисует <img> вместо текста. Подходят только локальные пути /media.
IMG_PREFIX = "[img] "

_ALLOWED_SCHEMES = {"http", "https"}
_MAX_PIXELS = 50_000_000
_TIMEOUT = 10.0


def _host_is_public(host: str) -> bool:
    try:
        infos = socket.getaddrinfo(host, None)
    except (socket.gaierror, UnicodeError):
        return False
    if not infos:
        return False
    for info in infos:
        try:
            ip = ipaddress.ip_address(info[4][0])
        except ValueError:
            return False
        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_reserved
            or ip.is_multicast
            or ip.is_unspecified
        ):
            return False
    return True


async def _download(url: str) -> bytes:
    parsed = urlparse(url)
    if parsed.scheme not in _ALLOWED_SCHEMES or not parsed.hostname:
        raise CliError("Нужна ссылка http(s) на картинку.")

    if not await asyncio.to_thread(_host_is_public, parsed.hostname):
        raise CliError("Эта ссылка ведёт на недоступный адрес.")

    headers = {"User-Agent": "bash.social image fetcher"}
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT, follow_redirects=False) as client:
            async with client.stream("GET", url, headers=headers) as response:
                if response.status_code != 200:
                    raise CliError(
                        f"Не удалось скачать картинку (HTTP {response.status_code})."
                    )
                length = response.headers.get("content-length")
                if length and length.isdigit() and int(length) > settings.image_max_bytes:
                    raise CliError("Картинка слишком большая.")
                buffer = bytearray()
                async for chunk in response.aiter_bytes():
                    buffer.extend(chunk)
                    if len(buffer) > settings.image_max_bytes:
                        raise CliError("Картинка слишком большая.")
    except httpx.HTTPError:
        raise CliError("Не удалось скачать картинку по ссылке.")

    if not buffer:
        raise CliError("По ссылке пусто.")
    return bytes(buffer)


#* Re-encodes to JPEG with a size cap, stripped metadata and a white
#* background for transparency. Runs in a thread: Pillow is blocking.
#/ Пережимает в JPEG с ограничением размера, без метаданных и на белом фоне
#* для прозрачных PNG. Запускается в потоке: Pillow блокирующий.
def _optimize(raw: bytes) -> bytes:
    try:
        image = Image.open(io.BytesIO(raw))
        if image.width * image.height > _MAX_PIXELS:
            raise CliError("Картинка слишком большая по разрешению.")
        image = ImageOps.exif_transpose(image)
        if image.mode in ("RGBA", "LA", "P"):
            image = image.convert("RGBA")
            background = Image.new("RGB", image.size, (255, 255, 255))
            background.paste(image, mask=image.split()[-1])
            image = background
        else:
            image = image.convert("RGB")
    except CliError:
        raise
    except (UnidentifiedImageError, OSError, ValueError):
        raise CliError("Это не похоже на картинку (jpeg/jpg/png/webp).")

    image.thumbnail((settings.image_max_side, settings.image_max_side))
    output = io.BytesIO()
    image.save(
        output, "JPEG", quality=settings.image_quality, optimize=True, progressive=True
    )
    return output.getvalue()


#* Fetches the URL, stores an optimized copy and returns its public path.
#* Identical images share one file (content-addressed by sha256).
#/ Скачивает URL, сохраняет сжатую копию и возвращает публичный путь.
#/ Одинаковые картинки лежат одним файлом (адресация по sha256).
async def fetch_and_cache(url: str) -> str:
    raw = await _download(url)
    data = await asyncio.to_thread(_optimize, raw)

    digest = hashlib.sha256(data).hexdigest()
    directory = Path(settings.media_dir)
    directory.mkdir(parents=True, exist_ok=True)
    name = f"{digest}.jpg"
    path = directory / name
    if not path.exists():
        path.write_bytes(data)
    return f"/media/{name}"
