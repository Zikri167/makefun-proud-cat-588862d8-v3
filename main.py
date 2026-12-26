#!/usr/bin/env python3
"""Deliver the proud-cat artwork to the contest output folder.

The picture ships next to this script as artwork.png. Before copying
it anywhere, the script sanity-checks that the file really is the
square PNG the contest expects, so a corrupted or swapped asset fails
loudly instead of producing a silent bad entry.
"""

import hashlib
import shutil
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "artwork.png"
TARGET = Path("/output/entry.png")

EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1024 * 1024  # contest ceiling: one mebibyte

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def read_png_dimensions(path):
    """Pull width/height out of the IHDR chunk without any imaging lib."""
    with path.open("rb") as handle:
        header = handle.read(33)
    if len(header) < 33 or not header.startswith(PNG_SIGNATURE):
        raise ValueError(f"{path.name} does not start with a PNG signature")
    chunk_length, chunk_type = struct.unpack(">I4s", header[8:16])
    if chunk_type != b"IHDR" or chunk_length < 13:
        raise ValueError(f"{path.name} is missing a proper IHDR chunk")
    width, height = struct.unpack(">II", header[16:24])
    return width, height


def check_artwork(path):
    if not path.is_file():
        raise FileNotFoundError(f"artwork not found beside main.py: {path}")
    size = path.stat().st_size
    if size == 0:
        raise ValueError("artwork.png is empty")
    if size > MAX_BYTES:
        raise ValueError(f"artwork.png is {size} bytes, over the 1 MiB limit")
    width, height = read_png_dimensions(path)
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise ValueError(
            f"artwork.png is {width}x{height}, expected "
            f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT}"
        )
    return size, width, height


def main():
    try:
        size, width, height = check_artwork(SOURCE)
    except (FileNotFoundError, ValueError) as problem:
        print(f"entry aborted: {problem}", file=sys.stderr)
        return 1

    # Safety net: never let the destination alias the artwork itself,
    # otherwise the copy could clobber the only validated original.
    if TARGET.resolve() == SOURCE.resolve():
        print("entry aborted: output path points at artwork.png", file=sys.stderr)
        return 1

    TARGET.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SOURCE, TARGET)

    if TARGET.stat().st_size != size:
        print(
            "entry aborted: copied file size differs from the "
            f"validated artwork ({TARGET.stat().st_size} vs {size} bytes)",
            file=sys.stderr,
        )
        return 1

    # Read the copy back and compare digests: the entry only counts as
    # delivered when the bytes on disk match the validated artwork.
    source_digest = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    target_digest = hashlib.sha256(TARGET.read_bytes()).hexdigest()
    if source_digest != target_digest:
        print(
            "entry aborted: copied file does not match artwork.png "
            f"(source sha256 {source_digest}, copy sha256 {target_digest})",
            file=sys.stderr,
        )
        return 1

    print(f"wrote {TARGET} ({width}x{height} PNG, {size} bytes)")
    print(f"sha256 {target_digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
