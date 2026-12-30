"""Check the upstream HTTP process, not Telegram authorization/connectivity."""

from urllib.error import HTTPError, URLError
from urllib.request import urlopen


def main() -> int:
    try:
        # The local origin must reject anonymous requests even when healthy.
        with urlopen("http://127.0.0.1:8765/mcp", timeout=3):
            return 1
    except HTTPError as exc:
        return 0 if exc.code == 401 else 1
    except (OSError, URLError):
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
