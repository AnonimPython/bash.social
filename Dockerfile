
# Application image build.
# Сборка образа приложения.
#* Build stage installs nothing heavy — plain python runtime is enough.
#/ Стадия сборки минимальна: обычный python-рантайм без лишних слоёв.

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /srv/app

#* Dependencies first, so the layer cache survives source edits.
#/ Зависимости ставим до копирования исходников — кэш слоёв не слетает при правках кода.
COPY pyproject.toml ./
RUN pip install --upgrade pip && pip install .

COPY app ./app

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
