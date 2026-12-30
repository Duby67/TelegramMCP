#!/bin/sh
set -eu
# Restrict substitution into the Caddyfile to safe base64url characters.
valid_token() {
    [ "${#1}" -ge 32 ] && [ "${#1}" -le 128 ] && case "$1" in
        *[!A-Za-z0-9_-]*) return 1 ;;
        *) return 0 ;;
    esac
}
if ! valid_token "${MCP_TOKEN:-}"; then
    echo "Gateway requires a random base64url MCP_TOKEN (32-128 characters)." >&2
    exit 1
fi
if ! UPSTREAM_TOKEN=$(cat /token/mcp.token) || ! valid_token "$UPSTREAM_TOKEN"; then
    echo "Gateway cannot read a valid upstream token. Start the upstream service first." >&2
    exit 1
fi
if [ "$MCP_TOKEN" = "$UPSTREAM_TOKEN" ]; then
    echo "Client and upstream tokens must be different." >&2
    exit 1
fi
export UPSTREAM_TOKEN
exec caddy run --config /opt/deploy/gateway.Caddyfile --adapter caddyfile
