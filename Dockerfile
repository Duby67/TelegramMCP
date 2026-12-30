FROM python:3.12-slim@sha256:a6e34c598f2467ed0e9a8d349809fcd8b5c603269512df273a0bb1784edc11b1 AS build
COPY --from=ghcr.io/astral-sh/uv:0.12.22 /uv /bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --python /usr/local/bin/python

FROM python:3.12-slim@sha256:a6e34c598f2467ed0e9a8d349809fcd8b5c603269512df273a0bb1784edc11b1
RUN groupadd --gid 10001 app && useradd --uid 10001 --gid app --no-create-home app \
    && install -d -o app -g app -m 700 /profile /profile/config/telegram-mcp /token
COPY --from=build /app/.venv /app/.venv
COPY --from=caddy:2.11.9-alpine@sha256:003a97808e781aa9f7e75cc2f43d34d461099031faf5e20faefb9f61126836f0 /usr/bin/caddy /tmp/caddy-original
# The official image grants CAP_NET_BIND_SERVICE to Caddy. Install a fresh inode
# without file capabilities: the non-root gateway listens above port 1024.
RUN install -m 0755 /tmp/caddy-original /usr/local/bin/caddy && rm /tmp/caddy-original
COPY --chown=10001:10001 deploy/config.toml /profile/config/telegram-mcp/config.toml
COPY deploy/gateway.Caddyfile deploy/gateway.sh deploy/healthcheck.py /opt/deploy/
COPY deploy/licenses/Caddy-LICENSE /usr/local/share/licenses/caddy/LICENSE
RUN chmod 600 /profile/config/telegram-mcp/config.toml
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    HOME=/profile XDG_CONFIG_HOME=/profile/config XDG_DATA_HOME=/profile/data \
    XDG_CACHE_HOME=/profile/cache \
    TELEGRAM_MCP_CONFIG=/profile/config/telegram-mcp/config.toml
USER app
WORKDIR /app
ENTRYPOINT ["telegram-mcp"]
CMD ["serve", "--transport", "http"]
