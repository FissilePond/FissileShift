"""Espera a que http://127.0.0.1:8000/health responda."""

from __future__ import annotations

import sys
import time
import urllib.error
import urllib.request

URL = "http://127.0.0.1:8000/health"
INTENTOS = 60
PAUSA = 0.2


def main() -> int:
    for _ in range(INTENTOS):
        try:
            with urllib.request.urlopen(URL, timeout=0.5) as r:
                if r.status == 200:
                    return 0
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(PAUSA)
    print("FissileShift no arranco a tiempo.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
