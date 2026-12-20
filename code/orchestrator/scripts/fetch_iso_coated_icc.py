"""Fetch ISO Coated v2 ICC into app/export/icc/ (run when network allows)."""

from __future__ import annotations

import struct
import sys
import urllib.request
from pathlib import Path

DEST = Path(__file__).resolve().parents[1] / "app" / "export" / "icc" / "ISOcoated_v2_eci.icc"
URLS = [
    "http://www.eci.org/_media/downloads/icc_profiles_from_eci/ISOcoated_v2_eci.icc",
    "http://www.eci.org/_media/downloads/icc_profiles_from_eci/ISOcoated_v2_300_eci.icc",
]


def valid_icc(data: bytes) -> bool:
    return len(data) > 128 and data[:1] != b"<" and struct.unpack(">I", data[:4])[0] == len(data)


def main() -> int:
    for url in URLS:
        try:
            print(f"try {url}")
            with urllib.request.urlopen(url, timeout=30) as resp:
                data = resp.read()
            if valid_icc(data):
                DEST.write_bytes(data)
                print(f"OK -> {DEST} ({len(data)} bytes)")
                return 0
            print(f"skip invalid payload ({len(data)} bytes)")
        except Exception as exc:  # noqa: BLE001
            print(f"fail: {exc}")
    print("未能下载有效 ICC；请手动放入 ISOcoated_v2_eci.icc 或使用 Artifex_CMYK_SWOP.icc 回退")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
