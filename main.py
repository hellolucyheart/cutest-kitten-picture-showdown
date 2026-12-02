"""Cutest Kitten Picture Showdown — make.fun bounty entry.

The task: send one AI-generated picture of a kitten, as endearing as
possible, as a single image file. A judge model compares pictures
pairwise, weighing cuteness at a glance first, then the warmth of the
kitten itself, the craft of light and colour, and the freshness of the
idea.

The picture this program writes: an original AI-generated photo of a
tiny cream-and-ginger kitten peeking out of a chunky knitted
mustard-yellow beanie, both little paws draped over the rim, its huge
round amber eyes looking straight up at the camera. The moment is a
small one — a kitten that has claimed a warm hat as its nest — told
with soft golden morning light and a blurred pastel background, in a
square, centred frame. No text, no people, no hands: the kitten is
the whole point of the picture.

The image ships in this repository as assets/kitten.png (900 x 900,
1,024,154 bytes — inside the gate's 1 MiB and 1024 x 1024 caps). This
program copies it to the grader's output path and verifies the copy
before finishing, so every run is deterministic: the same bytes,
every time, with exit code 0.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import struct
import sys

# The shipped picture, next to this file.
SHIPPED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "kitten.png")

# The gate's caps, from the bounty rules.
BYTE_CAP = 1_048_576
SIDE_CAP = 1024

_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def read_png_size(blob: bytes) -> tuple[int, int]:
    """Return (width, height) from a PNG's IHDR chunk, stdlib only.

    Raises ValueError when the bytes are not a well-formed PNG header.
    """
    if len(blob) < 33:
        raise ValueError("file too short to be a PNG")
    if blob[:8] != _PNG_MAGIC:
        raise ValueError("missing PNG signature")
    if blob[12:16] != b"IHDR":
        raise ValueError("first chunk is not IHDR")
    width, height = struct.unpack(">II", blob[16:24])
    return width, height


def check_picture(blob: bytes) -> tuple[int, int]:
    """Enforce the bounty gate on the shipped bytes; return its size."""
    width, height = read_png_size(blob)
    problems = []
    if len(blob) > BYTE_CAP:
        problems.append(f"{len(blob)} bytes exceeds the {BYTE_CAP} byte cap")
    if width > SIDE_CAP or height > SIDE_CAP:
        problems.append(f"{width}x{height} exceeds the {SIDE_CAP}x{SIDE_CAP} cap")
    if width != height:
        problems.append(f"{width}x{height} is not the square frame this entry uses")
    if problems:
        raise ValueError("; ".join(problems))
    return width, height


def write_entry(blob: bytes, out_dir: str) -> str:
    """Write the picture to <out_dir>/entry.png and read it back."""
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    shutil.copyfile(SHIPPED, path)
    with open(path, "rb") as handle:
        written = handle.read()
    if hashlib.sha256(written).digest() != hashlib.sha256(blob).digest():
        raise ValueError("read-back mismatch: the written file differs from the shipped picture")
    return path


def run(argv: list[str]) -> int:
    out_dir = argv[1] if len(argv) > 1 else os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    if not os.path.isfile(SHIPPED):
        print(f"missing shipped picture: {SHIPPED}", file=sys.stderr)
        return 1
    with open(SHIPPED, "rb") as handle:
        blob = handle.read()
    try:
        width, height = check_picture(blob)
        path = write_entry(blob, out_dir)
    except (ValueError, OSError) as exc:
        print(f"entry failed: {exc}", file=sys.stderr)
        return 1
    print(f"wrote {path}: {width}x{height} PNG, {len(blob)} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(run(sys.argv))
