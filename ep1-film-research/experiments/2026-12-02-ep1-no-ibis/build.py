#!/usr/bin/env python3
"""Build one unflashed E-P1 experiment from its description."""

import argparse
import hashlib
import json
import os
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "cli" / "src"))
from epm2mod import container  # noqa: E402

DESCRIPTION = {
    "name": "ep1-no-ibis-experimental-not-for-flashing",
    "base_sha256": "5d132d8482714294a8157f3dc857a93550fdd9a3c3e2cb42714daf4c2dcbe654",
    "model": "0680",
    "build": "1402",
    "block": 0,
    "offset": "0x2b8fe",
    "expect": "01",
    "new": "00",
}
LAYOUT = (
    (0x0, 0x0100, 0x40060000, 5373888),
    (0x520000, 0x0101, 0x40700000, 14680000),
    (0x1320000, 0x0106, 0x41500000, 2490304),
    (0x1580000, 0x0102, 0x40580000, 1572800),
)
SIZE = 24182848
TAIL_SIZE = 65600
SETTER = bytes.fromhex("8001fc832c1e1960de0000")
OUTPUT = ROOT / "build" / "ep1-experimental-not-for-flashing"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_description(path):
    description = json.loads(path.read_text(encoding="utf-8"))
    if description != DESCRIPTION:
        raise ValueError("build description does not match the E-P1 experiment")
    return description


def validate_image(data):
    if len(data) != SIZE:
        raise ValueError("wrong E-P1 container size")
    image = container.parse(data)
    if len(image.blocks) != len(LAYOUT):
        raise ValueError("wrong number of OE blocks")
    for block, expected in zip(image.blocks, LAYOUT):
        if (block.offset, block.kind, block.load_address, len(block.payload)) != expected:
            raise ValueError("unexpected OE block layout")
        if block.header[2:4] != bytes.fromhex("0680"):
            raise ValueError("wrong OE block model")
        if block.header[:28] != block.trailer[:28]:
            raise ValueError("OE header and trailer differ")
        if not block.checksum_ok:
            raise ValueError("invalid OE block checksum")
    if struct.unpack_from("<H", image.blocks[0].header, 16)[0] != 0x1402:
        raise ValueError("wrong main block build")
    if len(image.tail) != TAIL_SIZE or not image.tail.startswith(b"OM\x06\x80"):
        raise ValueError("unexpected OM tail")
    return image


def build(description, stock):
    if description != DESCRIPTION:
        raise ValueError("build description does not match the E-P1 experiment")
    original = validate_image(stock)
    if digest(stock) != description["base_sha256"]:
        raise ValueError("stock SHA-256 does not match the build description")
    offset = int(description["offset"], 0)
    payloads = [bytearray(block.payload) for block in original.blocks]
    if payloads[0][offset - 1 : offset - 1 + len(SETTER)] != SETTER:
        raise ValueError("E-P1 setter instructions differ from the expected bytes")
    payloads[0][offset] = 0
    result = container.serialize(original.with_payloads([bytes(p) for p in payloads]))
    rebuilt = validate_image(result)
    if rebuilt.tail != original.tail:
        raise ValueError("OM tail changed")
    for index, (before, after) in enumerate(zip(original.blocks, rebuilt.blocks)):
        if before.header != after.header or before.trailer[:28] != after.trailer[:28]:
            raise ValueError("OE block metadata changed")
        expected = bytes(payloads[index])
        if after.payload != expected:
            raise ValueError("unexpected payload change")
        if index and before.trailer != after.trailer:
            raise ValueError("an unchanged block trailer changed")
    changed = [i for i, (a, b) in enumerate(zip(stock, result)) if a != b]
    row, lane = divmod(offset, container.ROW)
    payload_byte = original.blocks[0].offset + container.HEADER_SIZE + row * container.ROW + container.LANES[lane]
    checksum_start = original.blocks[0].offset + container.HEADER_SIZE + len(original.blocks[0].payload) + 28
    allowed = {payload_byte, *range(checksum_start, checksum_start + 4)}
    if payload_byte not in changed or not set(changed) <= allowed:
        raise ValueError("unexpected encoded file changes")
    return result, changed


def write_candidate(folder, image):
    path = folder / "DCOLYMP" / "E0689999.BIN"
    path.parent.mkdir(parents=True, exist_ok=True)
    output = path.open("xb")
    try:
        with output:
            output.write(image)
            output.flush()
            os.fsync(output.fileno())
        if path.read_bytes() != image:
            raise ValueError("candidate read-back differs")
    except (OSError, ValueError):
        path.unlink()
        raise
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("description", type=Path)
    parser.add_argument("--stock", required=True, type=Path)
    args = parser.parse_args()
    try:
        workspace_build = (ROOT / "build").resolve()
        destination = (OUTPUT / "DCOLYMP" / "E0689999.BIN").resolve()
        if not workspace_build.is_relative_to(ROOT) or not destination.is_relative_to(workspace_build):
            raise ValueError("output must remain inside the workspace build folder")
        description = read_description(args.description)
        image, changed = build(description, args.stock.read_bytes())
        path = write_candidate(OUTPUT, image)
    except (OSError, ValueError, container.ContainerError) as error:
        parser.exit(1, f"build failed: {error}\n")
    print(f"EXPERIMENTAL - NOT FOR FLASHING: {path}")
    print(f"sha256 {digest(image)}")
    print("changed file offsets: " + ", ".join(hex(offset) for offset in changed))


if __name__ == "__main__":
    main()
