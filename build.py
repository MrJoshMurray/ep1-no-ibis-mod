#!/usr/bin/env python3
"""Build the experimental E-P1 no-IBIS firmware (BODY 1.5) from stock firmware 1.4."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
from pathlib import Path

import container

HERE = Path(__file__).resolve().parent
DESCRIPTION = {
    "name": "ep1-numeric-no-ibis-experimental",
    "base_sha256": "5d132d8482714294a8157f3dc857a93550fdd9a3c3e2cb42714daf4c2dcbe654",
    "model": "0680",
    "build": "1402",
    "marker_offset": "0x1dc652",
    "marker_expect": "f8b825",
    "marker_new": "2c3500",
    "ibis_offset": "0x2b8fe",
    "ibis_expect": "01",
    "ibis_new": "00",
}
#: SHA-256 of the output that was tested on a camera.
RESULT_SHA256 = "285a498496943da9da52ca28312931e65fb08af7d6474d667c680a61c5a44626"
#: File offset, kind, load address and payload length of each block of stock 1.4.
LAYOUT = (
    (0x0, 0x0100, 0x40060000, 5373888),
    (0x520000, 0x0101, 0x40700000, 14680000),
    (0x1320000, 0x0106, 0x41500000, 2490304),
    (0x1580000, 0x0102, 0x40580000, 1572800),
)
SIZE = 24182848
TAIL_SIZE = 65600
#: Stock instructions of the stabilizer type setter, from one byte before ``ibis_offset``.
SETTER = bytes.fromhex("8001fc832c1e1960de0000")
#: Stock instructions of the body version display, from ``CONTEXT_BEFORE`` bytes
#: before ``marker_offset``.
CONTEXT = bytes.fromhex(
    "f8b8243cf8922c802ef8922df8b8252044f8922e00f8922ff8670243048c5c0c5d14dd51"
)
CONTEXT_BEFORE = 12
CARD_PATH = Path("DCOLYMP") / "E0689999.BIN"


def digest(data: bytes) -> str:
    """Return the SHA-256 of ``data`` as lower-case hexadecimal."""
    return hashlib.sha256(data).hexdigest()


def validate_image(data: bytes) -> container.Container:
    """Parse an E-P1 firmware 1.4 file and check its layout and checksums.

    Raises:
        ValueError: if the size, block layout, model, build, header copy,
            checksum or tail differs from stock 1.4.
        container.ContainerError: if the data is not a firmware container.
    """
    if len(data) != SIZE:
        raise ValueError("wrong E-P1 container size")
    image = container.parse(data)
    if len(image.blocks) != len(LAYOUT):
        raise ValueError("wrong number of OE blocks")
    for block, expected in zip(image.blocks, LAYOUT):
        if (block.offset, block.kind, block.load_address, len(block.payload)) != expected:
            raise ValueError("unexpected OE block layout")
        if block.header[2:4] != bytes.fromhex(DESCRIPTION["model"]):
            raise ValueError("wrong OE block model")
        if block.header[:28] != block.trailer[:28]:
            raise ValueError("OE header and trailer differ")
        if not block.checksum_ok:
            raise ValueError("invalid OE block checksum")
    if struct.unpack_from("<H", image.blocks[0].header, 16)[0] != int(DESCRIPTION["build"], 16):
        raise ValueError("wrong main block build")
    if len(image.tail) != TAIL_SIZE or not image.tail.startswith(b"OM\x06\x80"):
        raise ValueError("unexpected OM tail")
    return image


def _replace(payload: bytearray, offset: int, expect: str, new: str, what: str) -> bytes:
    expected, replacement = bytes.fromhex(expect), bytes.fromhex(new)
    if len(expected) != len(replacement) or payload[offset : offset + len(expected)] != expected:
        raise ValueError(f"invalid {what} instruction")
    payload[offset : offset + len(expected)] = replacement
    return replacement


def build(description: dict[str, str], stock: bytes) -> tuple[bytes, list[int]]:
    """Apply the two edits to the stock file and check the result.

    Returns:
        The new file and the file offsets of the bytes that changed.

    Raises:
        ValueError: if the description, the stock file or the result is not
            what this build expects.
        container.ContainerError: if a file is not a firmware container.
    """
    if description != DESCRIPTION:
        raise ValueError("build description does not match this build")
    if digest(stock) != description["base_sha256"]:
        raise ValueError("stock SHA-256 does not match the build description")
    original = validate_image(stock)
    payloads = [bytearray(block.payload) for block in original.blocks]
    main = payloads[0]

    marker_offset = int(description["marker_offset"], 0)
    start = marker_offset - CONTEXT_BEFORE
    if main[start : start + len(CONTEXT)] != CONTEXT:
        raise ValueError("E-P1 body version instructions differ from the expected bytes")
    marker = _replace(main, marker_offset, description["marker_expect"], description["marker_new"], "marker")

    ibis_offset = int(description["ibis_offset"], 0)
    if main[ibis_offset - 1 : ibis_offset - 1 + len(SETTER)] != SETTER:
        raise ValueError("E-P1 setter instructions differ from the expected bytes")
    ibis = _replace(main, ibis_offset, description["ibis_expect"], description["ibis_new"], "stabilizer")

    result = container.serialize(original.with_payloads([bytes(p) for p in payloads]))
    rebuilt = validate_image(result)
    if rebuilt.tail != original.tail:
        raise ValueError("OM tail changed")
    for index, (before, after) in enumerate(zip(original.blocks, rebuilt.blocks)):
        if before.header != after.header or before.trailer[:28] != after.trailer[:28]:
            raise ValueError("OE block metadata changed")
        if after.payload != bytes(payloads[index]):
            raise ValueError("unexpected payload change")
        if index and before.trailer != after.trailer:
            raise ValueError("an unchanged block trailer changed")

    block = original.blocks[0]
    expected_file = bytearray(stock)
    payload_positions = set()
    for offset, data in ((marker_offset, marker), (ibis_offset, ibis)):
        for index, value in enumerate(data):
            row, lane = divmod(offset + index, container.ROW)
            position = block.offset + container.HEADER_SIZE + row * container.ROW + container.LANES[lane]
            expected_file[position] = value ^ 0xFF
            payload_positions.add(position)
    checksum_start = block.offset + container.HEADER_SIZE + len(block.payload) + 28
    expected_file[checksum_start : checksum_start + 4] = rebuilt.blocks[0].trailer[28:]
    if result != bytes(expected_file):
        raise ValueError("unexpected encoded file changes")
    changed = [i for i, (before, after) in enumerate(zip(stock, result)) if before != after]
    if not payload_positions.issubset(changed):
        raise ValueError("not all patch bytes changed")
    return result, changed


def check_tested(image: bytes) -> None:
    """Raise ValueError unless ``image`` is the file that was tested on a camera."""
    if digest(image) != RESULT_SHA256:
        raise ValueError("output SHA-256 does not match the tested build")


def write_candidate(folder: Path, image: bytes) -> Path:
    """Write ``image`` as ``DCOLYMP/E0689999.BIN`` under ``folder`` and read it back.

    Raises:
        FileExistsError: if the file is already there. It is not overwritten.
        ValueError: if the read-back differs. The file is then deleted.
    """
    path = folder / CARD_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    output = path.open("xb")
    try:
        with output:
            output.write(image)
            output.flush()
            os.fsync(output.fileno())
        if path.read_bytes() != image:
            raise ValueError("read-back differs")
    except (OSError, ValueError):
        path.unlink()
        raise
    return path


def main() -> None:
    """Build the file from the command line."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock", required=True, type=Path, help="stock file OLY_E_068_1402_0000_0000.BIN")
    parser.add_argument("--output", type=Path, default=HERE / "build", help="output folder (default: build)")
    args = parser.parse_args()
    try:
        description = json.loads((HERE / "build.json").read_text(encoding="utf-8"))
        image, changed = build(description, args.stock.read_bytes())
        check_tested(image)
        path = write_candidate(args.output, image)
    except (OSError, ValueError, container.ContainerError) as error:
        parser.exit(1, f"build failed: {error}\n")
    print(f"EXPERIMENTAL: {path}")
    print(f"sha256 {digest(image)}")
    print("changed file offsets: " + ", ".join(hex(offset) for offset in changed))


if __name__ == "__main__":
    main()
