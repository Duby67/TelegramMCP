"""Check an HTTP transport, not Telegram authorization/connectivity."""

import sys
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


def main(port: int = 8765) -> int:
    try:
        # The local origin must reject anonymous requests even when healthy.
        with urlopen(f"http://127.0.0.1:{port}/mcp", timeout=3):
            return 1
    except HTTPError as exc:
        return 0 if exc.code == 401 else 1
    except (OSError, URLError):
        return 1


if __name__ == "__main__":
    raise SystemExit(main(int(sys.argv[1])) if len(sys.argv) > 1 else main())
