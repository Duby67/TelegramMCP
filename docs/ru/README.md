# TelegramMCP

[English](../../README.md) · **Русский**

Серверная поставка [Telegram Context MCP](https://github.com/egor-fedorov/telegram-mcp)
для VPS и локальной отладки. Используется закреплённый пакет
`telegram-context-mcp` из PyPI. Собственного Telegram-клиента, реализации MCP
и механизма разрешений больше нет.

## Docker

Установите Docker Compose v2 (на Windows — Docker Desktop с Linux-контейнерами).

```sh
git clone https://github.com/Duby67/TelegramMCP.git
cd TelegramMCP
cp .env.example .env
docker build -t telegram-mcp:local .
```

В `.env` установите `MCP_IMAGE=telegram-mcp:local` и новый случайный `MCP_TOKEN`:
`python -c "import secrets; print(secrets.token_urlsafe(32))"`.
Ранее опубликованный образ относится к старой реализации; после выхода новой
версии можно закрепить её в `MCP_IMAGE` и использовать `docker compose pull`.

Получите API ID и hash на [my.telegram.org](https://my.telegram.org/apps).
Войдите самостоятельно в терминале и выберите только необходимые чаты/папки:

```sh
docker compose stop gateway telegram-mcp
docker compose run --rm telegram-mcp login --qr
docker compose run --rm telegram-mcp configure
docker compose up -d
docker compose ps
```

Без `--qr` доступен вход по номеру и коду. Учётные данные сохраняются в приватном
томе. Не отправляйте токены и коды в чат. Чтение ограничено выбранными источниками,
отправка сообщений отключена по умолчанию. Все разрешения настраиваются через
[официальный CLI](https://github.com/egor-fedorov/telegram-mcp/blob/v0.11.0/docs/configuration.md).

### Подключение

Локальный адрес: `http://127.0.0.1:8000/mcp` (порт настраивается в `.env`).
В конфигурации Codex:

```toml
[mcp_servers.telegram]
url = "http://127.0.0.1:8000/mcp"
bearer_token_env_var = "TELEGRAM_MCP_CLIENT_TOKEN"
```

Задайте этой переменной окружения значение `MCP_TOKEN`. Проверьте `get_status`
и историю одного разрешённого тестового чата.

На VPS оставьте проброс порта на loopback. Используйте HTTPS reverse proxy на
хосте ([пример Caddyfile](../../deploy/Caddyfile)) или SSH-туннель. Gateway
проверяет отдельный клиентский bearer-токен и направляет запрос upstream по
внутреннему loopback; секрет upstream клиентам не передаётся.
Сценарий рассчитан на один аккаунт и доверенных клиентов. OAuth и непосредственная
интеграция с ChatGPT/Dot пока не реализованы.

### Обслуживание

Перед повторным входом, изменением разрешений и обслуживанием сессии остановите
gateway и основной сервис. Диагностика остановленного сервиса:
`docker compose run --rm telegram-mcp doctor`. Работающий сервис проверяйте через
`get_status`. Docker healthcheck проверяет транспорт, не авторизацию в Telegram.

При изменении токена или образа:
`docker compose up -d --force-recreate`. Не меняйте токен upstream при работающем
сервисе. Состояние хранится в новых томах `telegram-profile-v2` и
`telegram-origin-token` отдельно от старого `telegram-session`.
Выполните новый вход и конфигурацию; старый том не изменяется. Резервные копии
сессии и токенов храните приватно. Не используйте `down -v` для обычной остановки.

## Локальная отладка без Docker

Python 3.12 и [uv](https://docs.astral.sh/uv/):

```sh
uv sync --locked --python 3.12
uv run --locked telegram-mcp login
uv run --locked telegram-mcp configure
uv run --locked telegram-mcp serve --transport http
```

Upstream слушает `127.0.0.1:8765/mcp` и использует собственное локальное хранилище.
Подключить агента можно через `telegram-mcp connect` либо STDIO.
Для изолированной отладки используйте отдельный абсолютный путь
`TELEGRAM_MCP_CONFIG` и отдельные пути сессии/токена в TOML.

## Проверки

```sh
uv sync --locked --python 3.12
uv run --locked python -m unittest discover -s tests -v
git diff --check
```

Проверки не подключаются к реальному аккаунту Telegram. Приёмку с разрешённым
тестовым чатом следует выполнять отдельно. Исходный пакет распространяется под MIT
с сохранением сведений об авторстве в устанавливаемой дистрибуции.
