#!/usr/bin/env python3
"""Shiba Barista Latte Art Sprint entry.

Writes the shipped artwork (scene.jpg, a 1024x1024 JPEG) to
/output/entry.png after validating it against the competition gate:
whole JPEG, square, at most 1024x1024, at most 1 MiB. Standard
library only, deterministic, no network.
"""

import os
import struct
import sys
from pathlib import Path

MAX_BYTES = 1_048_576
MAX_SIDE = 1024
HERE = Path(__file__).resolve().parent
ARTWORK = HERE / "scene.jpg"


def jpeg_dimensions(data: bytes) -> tuple[int, int]:
    """Return (width, height) parsed from the JPEG SOF segment."""
    if len(data) < 4 or data[0:2] != b"\xff\xd8":
        raise SystemExit("scene.jpg is not a JPEG (missing SOI marker)")
    if data[-2:] != b"\xff\xd9":
        raise SystemExit("scene.jpg is not a whole JPEG (missing EOI marker)")
    if data.find(b"\xff\xd8", 2) != -1:
        raise SystemExit("scene.jpg contains a second JPEG stream")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise SystemExit("scene.jpg has a corrupt JPEG segment header")
        marker = data[pos + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        length = struct.unpack(">H", data[pos + 2 : pos + 4])[0]
        if length < 2 or pos + 2 + length > len(data):
            raise SystemExit("scene.jpg has a truncated JPEG segment")
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack(">HH", data[pos + 5 : pos + 9])
            return width, height
        if marker == 0xDA:
            break
        pos += 2 + length
    raise SystemExit("scene.jpg has no JPEG start-of-frame segment")


def validate(data: bytes) -> tuple[int, int]:
    """Check the artwork against the gate; return its dimensions."""
    if not data:
        raise SystemExit("scene.jpg is empty")
    if len(data) > MAX_BYTES:
        raise SystemExit(f"scene.jpg is {len(data)} bytes, over the 1 MiB gate")
    width, height = jpeg_dimensions(data)
    if (width, height) != (MAX_SIDE, MAX_SIDE):
        raise SystemExit(
            f"scene.jpg is {width}x{height}, gate wants exactly 1024x1024"
        )
    return width, height


def main() -> int:
    data = ARTWORK.read_bytes()
    width, height = validate(data)
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.png"
    staging = out_dir / ".entry.png.tmp"
    staging.write_bytes(data)
    os.replace(staging, target)
    print(f"wrote {target} ({width}x{height} JPEG, {len(data)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
