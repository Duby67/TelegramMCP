# TelegramMCP

**English** · [Русский](docs/ru/README.md)

Self-hosted deployment of [Telegram Context MCP](https://github.com/egor-fedorov/telegram-mcp)
for a Linux server or a local development machine. TelegramMCP packages the upstream
PyPI distribution `telegram-context-mcp` at a locked version; it does not implement its
own Telegram client, MCP tools, or access policies.

## Architecture

```text
MCP client -- HTTPS (server) / loopback (local) --> gateway :8080
                                                     |
                          private upstream token + loopback :8765
                                                     |
                                   Telegram Context MCP --> Telegram
```

The two services share a network namespace, not account files. Only the authenticated
gateway is published, on host loopback by default. The upstream token and Telegram
profile have separate volumes. Both containers run as a non-root user with restricted
resources. The gateway rejects browser Origin headers; it is intended for MCP hosts.

This is a single-account, trusted-client deployment, not a multi-user Telegram SaaS.
OAuth and direct ChatGPT/Dot compatibility are not implemented or verified.

## Docker (server or local)

Requirements: Docker with Compose v2. On Windows, use Docker Desktop with Linux
containers. Clone this repository and open its directory:

```sh
git clone https://github.com/Duby67/TelegramMCP.git
cd TelegramMCP
cp .env.example .env
```

Generate a different random client token with
`python -c "import secrets; print(secrets.token_urlsafe(32))"`.
Set `MCP_TOKEN` in the private `.env` file. Do not share it in chat or commit it.

Build this checkout before running it (the previously published image uses the old
implementation):

```sh
docker build -t telegram-mcp:local .
```

Set `MCP_IMAGE=telegram-mcp:local` in `.env`. After a deployment release is published,
you can instead pin its published GHCR version or digest and use `docker compose pull`.

Sign in interactively as the operator. Obtain an API ID and hash at
[my.telegram.org](https://my.telegram.org/apps); enter them only in the terminal.
The upstream login command saves the configuration and Telegram session privately.

```sh
docker compose stop gateway telegram-mcp
docker compose run --rm telegram-mcp login --qr
docker compose run --rm telegram-mcp configure
docker compose up -d
docker compose ps
```

Use `login` without `--qr` for phone-code login. Configure only the chats or folders the
agent needs. Reading and writing are denied by default until the operator explicitly
configures the corresponding permissions. See [upstream configuration](https://github.com/egor-fedorov/telegram-mcp/blob/v0.11.0/docs/configuration.md).

For Codex, the endpoint is `http://127.0.0.1:8000/mcp` (adjust for `MCP_PORT`).
Configure the client bearer token via its environment/secrets mechanism, not a
committed settings file:

```toml
[mcp_servers.telegram]
url = "http://127.0.0.1:8000/mcp"
bearer_token_env_var = "TELEGRAM_MCP_CLIENT_TOKEN"
```

Set that client variable to the same value as `MCP_TOKEN`. Test with `get_status`,
then read an explicitly permitted test chat. A healthy Docker container indicates an
available authenticated transport, not a connected/authorized Telegram account.

### Remote access

Keep the Compose host port on loopback. On a VPS, configure a host reverse proxy with
TLS, for example [deploy/Caddyfile](deploy/Caddyfile). Point DNS at the server, replace
the example domain, and use `https://your-host/mcp` in the client. The proxy must
preserve Authorization and MCP session headers and stream responses.
Alternatively, use an SSH tunnel to the loopback port. Never publish port 8765 or
expose the upstream token; do not make a client endpoint public without TLS and
authentication. The gateway has a separate bearer credential and does not change
upstream permissions. Start with read-only; only enable write operations locally
after verifying the client presents any required human confirmation.

### Operations

Stop **both** services before interactive login, configuration, or session
maintenance. Use `docker compose run --rm telegram-mcp doctor` for local diagnostics;
use `get_status` while the service is running. Use `docker compose logs` for
startup errors. After changing the client token or image, recreate both containers
with `docker compose up -d --force-recreate`; do not rotate the backend token while
the server is running.

The new named volumes are `telegram-profile-v2` and `telegram-origin-token`.
They are intentionally distinct from the original project's `telegram-session`
volume and incompatible permission database. Authenticate and configure the new
profile explicitly; the original volume remains untouched. Back up the private
profile and token securely while the service is stopped. Never run
`docker compose down -v` unless you intend to delete the new account state.

For rollback, stop the new services and use the previously verified image, Compose
file and its original volume. Do not assume database downgrades are safe.

## Native local debugging

Use Python 3.12 and [uv](https://docs.astral.sh/uv/). No Docker or gateway is required:

```sh
uv sync --locked --python 3.12
uv run --locked telegram-mcp --version
uv run --locked telegram-mcp login
uv run --locked telegram-mcp configure
uv run --locked telegram-mcp serve --transport http
```

This standard upstream CLI uses the local user's private configuration and state, not
the Docker profile. It listens at `127.0.0.1:8765/mcp`; configure clients with
`telegram-mcp connect` or use upstream STDIO mode. For an isolated debug profile, set
a separate absolute `TELEGRAM_MCP_CONFIG` and distinct session/token paths in its
TOML; do not run two session owners against the same files.

## Development

```sh
uv sync --locked --python 3.12
uv run --locked python -m unittest discover -s tests -v
git diff --check
```

Tests validate the installed upstream CLI, configuration and gateway. The container
CI smoke test starts a new empty profile and checks MCP initialization and exposed
tools without logging into Telegram. Live acceptance uses one explicitly authorized
test chat and must be performed separately. The upstream source and published package
are MIT-licensed; their license/attribution remain in the installed distribution.
