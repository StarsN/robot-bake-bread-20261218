#!/usr/bin/env python3
"""Write the entry picture for 'One Image: A Friendly Robot Trying to Bake Bread'.

The picture itself ships in this repository as ``bread.jpg`` (1024x1024 JPEG):
a tiny flour-dusted kitchen robot in a tilted baker's hat and apron, proudly
hoisting an enormous, hilariously lopsided sourdough loaf over its head on a
sunlit kitchen counter. This program validates that shipped image and writes
it to ``/output/entry.png`` exactly as the competition gate requires
(a whole PNG or JPEG, 1024x1024, at most 1 MiB). Standard library only.
"""

import hashlib
import os
import struct
import sys

EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1_048_576  # 1 MiB gate cap
ASSET_NAME = "bread.jpg"


def jpeg_dimensions(data: bytes) -> tuple[int, int]:
    """Return (width, height) parsed from a JPEG's start-of-frame segment."""
    if len(data) < 4 or data[0] != 0xFF or data[1] != 0xD8:
        raise ValueError("asset is not a JPEG (missing SOI marker)")
    if data[-2] != 0xFF or data[-1] != 0xD9:
        raise ValueError("asset is not a whole JPEG (missing EOI marker)")
    i = 2
    sof_markers = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                   0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
    while i + 4 <= len(data):
        if data[i] != 0xFF:
            raise ValueError(f"corrupt JPEG segment at offset {i}")
        marker = data[i + 1]
        if marker in sof_markers:
            height, width = struct.unpack(">HH", data[i + 5:i + 9])
            return width, height
        if marker == 0xDA:  # start of scan: no SOF found before image data
            break
        segment_length = struct.unpack(">H", data[i + 2:i + 4])[0]
        i += 2 + segment_length
    raise ValueError("no start-of-frame segment found in JPEG")


def load_entry_image() -> bytes:
    here = os.path.dirname(os.path.abspath(__file__))
    asset_path = os.path.join(here, ASSET_NAME)
    with open(asset_path, "rb") as fh:
        data = fh.read()
    if len(data) > MAX_BYTES:
        raise ValueError(f"entry image is {len(data)} bytes, over the 1 MiB cap")
    width, height = jpeg_dimensions(data)
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise ValueError(
            f"entry image is {width}x{height}, expected "
            f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT}"
        )
    return data


def output_path() -> str:
    """The grader reads /output/entry.png; fall back to ./output locally."""
    try:
        os.makedirs("/output", exist_ok=True)
        probe = os.path.join("/output", ".write-probe")
        with open(probe, "wb") as fh:
            fh.write(b"")
        os.remove(probe)
        return "/output/entry.png"
    except OSError:
        local = os.path.join(os.getcwd(), "output")
        os.makedirs(local, exist_ok=True)
        return os.path.join(local, "entry.png")


def main() -> int:
    data = load_entry_image()
    dest = output_path()
    with open(dest, "wb") as fh:
        fh.write(data)
    # Read the artifact back and confirm it is byte-for-byte the shipped
    # picture, so a truncated write can never reach the gate unnoticed.
    with open(dest, "rb") as fh:
        written = fh.read()
    if hashlib.sha256(written).digest() != hashlib.sha256(data).digest():
        raise ValueError(f"written entry at {dest} does not match the asset")
    print(f"wrote {dest}: {len(data)} bytes, "
          f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT} JPEG, sha256 verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
