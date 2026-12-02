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
import zlib

# The shipped picture, next to this file.
SHIPPED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "kitten.png")

# The gate's caps, from the bounty rules.
BYTE_CAP = 1_048_576
SIDE_CAP = 1024

_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
_IHDR_LEN = 25  # 8 magic + 4 length + 4 "IHDR" + 13 data + 4 CRC


class EntryError(Exception):
    """A fatal problem with the shipped picture or the output path."""


def log(message: str) -> None:
    """One short progress line on stdout; errors go to stderr in run()."""
    print(f"[kitten] {message}")


def read_png_size(blob: bytes) -> tuple[int, int]:
    """Return (width, height) from a PNG's IHDR chunk, stdlib only.

    Raises EntryError when the bytes are not a well-formed PNG header,
    including a bad IHDR CRC — a truncated or hand-edited file must
    never slip through as a valid picture.
    """
    if len(blob) < _IHDR_LEN:
        raise EntryError(f"file too short to be a PNG ({len(blob)} bytes)")
    if blob[:8] != _PNG_MAGIC:
        raise EntryError("missing PNG signature")
    if blob[8:12] != struct.pack(">I", 13) or blob[12:16] != b"IHDR":
        raise EntryError("first chunk is not a 13-byte IHDR")
    width, height = struct.unpack(">II", blob[16:24])
    if width == 0 or height == 0:
        raise EntryError(f"invalid dimensions {width}x{height}")
    crc_stored = struct.unpack(">I", blob[29:33])[0]
    crc_actual = zlib.crc32(b"IHDR" + blob[16:29]) & 0xFFFFFFFF
    if crc_stored != crc_actual:
        raise EntryError("IHDR CRC mismatch: file is corrupt or truncated")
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
        raise EntryError("; ".join(problems))
    return width, height


def load_shipped() -> bytes:
    """Read the shipped picture; raise EntryError with a clear cause."""
    if not os.path.isfile(SHIPPED):
        raise EntryError(f"missing shipped picture: {SHIPPED}")
    try:
        with open(SHIPPED, "rb") as handle:
            return handle.read()
    except OSError as exc:
        raise EntryError(f"cannot read shipped picture: {exc}") from exc


def verify_file(path: str, expected: bytes) -> tuple[int, int]:
    """Re-read a written file and prove it matches the shipped bytes.

    Returns the picture size; raises EntryError on any mismatch.
    """
    try:
        with open(path, "rb") as handle:
            written = handle.read()
    except OSError as exc:
        raise EntryError(f"cannot read back {path}: {exc}") from exc
    if hashlib.sha256(written).digest() != hashlib.sha256(expected).digest():
        raise EntryError("read-back mismatch: the written file differs from the shipped picture")
    return check_picture(written)


def write_entry(blob: bytes, out_dir: str) -> str:
    """Write the picture to <out_dir>/entry.png and verify the copy."""
    try:
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "entry.png")
        shutil.copyfile(SHIPPED, path)
    except OSError as exc:
        raise EntryError(f"cannot write entry to {out_dir}: {exc}") from exc
    verify_file(path, blob)
    return path


def verify_only() -> int:
    """--verify: check the shipped picture without writing anything."""
    try:
        blob = load_shipped()
        width, height = check_picture(blob)
    except EntryError as exc:
        print(f"[kitten] verify failed: {exc}", file=sys.stderr)
        return 1
    log(f"verify ok: {width}x{height} PNG, {len(blob)} bytes, sha256 "
        f"{hashlib.sha256(blob).hexdigest()[:16]}…")
    return 0


def run(argv: list[str]) -> int:
    args = [a for a in argv[1:] if a != "--verify"]
    if "--verify" in argv[1:]:
        return verify_only()
    out_dir = args[0] if args else os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        blob = load_shipped()
        log(f"loaded shipped picture: {len(blob)} bytes")
        width, height = check_picture(blob)
        log(f"gate ok: {width}x{height} PNG within {BYTE_CAP} bytes / {SIDE_CAP}x{SIDE_CAP}")
        path = write_entry(blob, out_dir)
    except EntryError as exc:
        print(f"[kitten] entry failed: {exc}", file=sys.stderr)
        return 1
    log(f"wrote {path}: {width}x{height} PNG, {len(blob)} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(run(sys.argv))
