"""Make a dense E-P1 synthetic RAW and its patch layout from the verified donor."""

import argparse
import hashlib
import io
import itertools
import struct
import sys
from pathlib import Path

import numpy as np
import rawpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "2026-11-09-film-portra"))
import orfcodec

DONOR_HASH = "ad407dc1b426baa59db5935d9ce9a0ea34b460059444dd67907381347bcd68de"
HEIGHT, WIDTH = 3084, 4100
ROWS, COLS, PATCH = 40, 60, 64
X0, Y0 = 130, 262
STRIP_OFFSET, STRIP_LENGTH = 1449472, 10927229


def layout():
    """Make a deterministic raw-RGB sample set with distinct held-out colors."""
    rng = np.random.default_rng(20261202)
    markers = np.array([(r, c) for r in range(0, ROWS, 8) for c in range(0, COLS, 8)])
    free = np.array([(r, c) for r in range(ROWS) for c in range(COLS) if r % 8 or c % 8])
    levels = [0, 30, 75, 150, 300, 600, 1200]
    cube = np.array(list(itertools.product(levels, repeat=3)), dtype=np.int32)
    gray = np.rint(np.linspace(0, 1, 256) ** 2 * 1600).astype(np.int32)
    gray = np.repeat(gray[:, None], 3, axis=1)
    blocked = {tuple(v) for v in np.concatenate((cube, gray))}
    random_values = []
    while len(random_values) < 389:
        limit = 801 if len(random_values) < 189 else 1601
        candidate = tuple(int(v) for v in rng.integers(0, limit, 3))
        if candidate not in blocked:
            blocked.add(candidate)
            random_values.append(candidate)
    random_values = np.asarray(random_values, dtype=np.int32)
    rgb = np.concatenate((gray, np.tile(cube, (5, 1)), random_values))
    kinds = np.concatenate((
        np.full(len(gray), 1), np.full(len(cube) * 5, 2),
        np.full(289, 3), np.full(100, 4),
    ))
    if len(free) != len(rgb):
        raise ValueError("sample set does not fit the grid")
    positions = free[rng.permutation(len(free))]
    return positions, rgb, kinds, markers


def raw_image(positions, rgb, markers):
    """Place raw samples on the E-P1 Bayer grid."""
    image = np.empty((HEIGHT, WIDTH), dtype=np.int32)
    image[0::2, 0::2] = 64
    image[0::2, 1::2] = 64
    image[1::2, 0::2] = 65
    image[1::2, 1::2] = 65
    for (row, col), (red, green, blue) in zip(positions, rgb):
        y, x = Y0 + row * PATCH, X0 + col * PATCH
        block = image[y:y + PATCH, x:x + PATCH]
        block[0::2, 0::2] = 64 + red
        block[0::2, 1::2] = 64 + green
        block[1::2, 0::2] = 65 + green
        block[1::2, 1::2] = 65 + blue
    for row, col in markers:
        y, x = Y0 + row * PATCH, X0 + col * PATCH
        block = image[y:y + PATCH, x:x + PATCH]
        block[0::2, 0::2] = 64 + 1600
        block[0::2, 1::2] = 64 + 1600
        block[1::2, 0::2] = 65 + 1600
        block[1::2, 1::2] = 65 + 1600
    return image


def replace_strip(source, encoded):
    """Replace the donor strip and its single TIFF length entry."""
    if source[:4] != b"IIRO" or STRIP_OFFSET + STRIP_LENGTH != len(source):
        raise ValueError("unexpected donor format or strip extent")
    header = bytearray(source[:STRIP_OFFSET])
    ifd = struct.unpack_from("<I", header, 4)[0]
    count = struct.unpack_from("<H", header, ifd)[0]
    found = 0
    for i in range(count):
        entry = ifd + 2 + i * 12
        tag, kind, n, value = struct.unpack_from("<HHII", header, entry)
        if tag == 279:
            if (kind, n, value) != (4, 1, STRIP_LENGTH):
                raise ValueError("unexpected donor strip length tag")
            struct.pack_into("<I", header, entry + 8, len(encoded))
            found += 1
    if found != 1:
        raise ValueError("expected exactly one donor strip length tag")
    encoded[:7] = np.frombuffer(source[STRIP_OFFSET:STRIP_OFFSET + 7], dtype=np.uint8)
    return bytes(header) + encoded.tobytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("donor", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("layout", type=Path)
    args = parser.parse_args()
    if args.output == args.layout or args.output.exists() or args.layout.exists():
        raise FileExistsError("output and layout must be new, different files")
    source = args.donor.read_bytes()
    if hashlib.sha256(source).hexdigest() != DONOR_HASH:
        raise ValueError("donor hash does not match the recorded E-P1 ORF")
    with rawpy.imread(io.BytesIO(source)) as raw:
        if (raw.raw_image.shape != (HEIGHT, WIDTH)
                or raw.raw_pattern.tolist() != [[0, 1], [3, 2]]
                or raw.black_level_per_channel != [64, 64, 65, 65]):
            raise ValueError("donor raw geometry, CFA or black levels changed")
    pos, rgb, kind, markers = layout()
    image = raw_image(pos, rgb, markers)
    encoded = orfcodec.encode(image)
    result = replace_strip(source, encoded)
    with rawpy.imread(io.BytesIO(result)) as raw:
        if (raw.raw_image.shape != image.shape
                or raw.raw_pattern.tolist() != [[0, 1], [3, 2]]
                or not np.array_equal(raw.raw_image, image)):
            raise ValueError("LibRaw did not reproduce the synthetic raw")
    with args.output.open("xb") as stream:
        stream.write(result)
    with args.layout.open("xb") as stream:
        np.savez(stream, pos=pos, raw_rgb=rgb, kind=kind, markers=markers,
                 width=WIDTH, height=HEIGHT, patch=PATCH, x0=X0, y0=Y0)
    print("Synthetic RAW bytes:", len(result))
    print("Synthetic RAW SHA-256:", hashlib.sha256(result).hexdigest())
    print("Data patches:", len(pos), "markers:", len(markers), "held-out:", int((kind == 4).sum()))


if __name__ == "__main__":
    main()
