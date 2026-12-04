#!/usr/bin/env python3
"""Build a display-only E-P1 marker experiment, not for flashing."""

import argparse
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE_BUILDER = ROOT / "experiments" / "2026-12-02-ep1-no-ibis" / "build.py"
spec = importlib.util.spec_from_file_location("ep1_common_build", BASE_BUILDER)
common = importlib.util.module_from_spec(spec)
spec.loader.exec_module(common)
container = common.container

DESCRIPTION = {
    "name": "ep1-version-marker-experimental-not-for-flashing",
    "base_sha256": "5d132d8482714294a8157f3dc857a93550fdd9a3c3e2cb42714daf4c2dcbe654",
    "model": "0680",
    "build": "1402",
    "block": 0,
    "offset": "0x1dc652",
    "expect": "f8b825",
    "new": "2c4500",
}
CONTEXT = bytes.fromhex(
    "f8b8243cf8922c802ef8922df8b8252044f8922e00f8922ff8670243048c5c0c5d14dd51"
)
CONTEXT_BEFORE = 12
OUTPUT = ROOT / "build" / "ep1-version-marker-experimental-not-for-flashing"


def build(description, stock):
    if description != DESCRIPTION:
        raise ValueError("build description does not match the E-P1 marker experiment")
    original = common.validate_image(stock)
    if common.digest(stock) != description["base_sha256"]:
        raise ValueError("stock SHA-256 does not match the build description")
    offset = int(description["offset"], 0)
    expected = bytes.fromhex(description["expect"])
    replacement = bytes.fromhex(description["new"])
    payloads = [bytearray(block.payload) for block in original.blocks]
    if payloads[0][offset - CONTEXT_BEFORE : offset - CONTEXT_BEFORE + len(CONTEXT)] != CONTEXT:
        raise ValueError("E-P1 body version instructions differ from the expected bytes")
    if payloads[0][offset : offset + len(expected)] != expected or len(expected) != len(replacement):
        raise ValueError("invalid marker instruction")
    payloads[0][offset : offset + len(expected)] = replacement
    result = container.serialize(original.with_payloads([bytes(p) for p in payloads]))
    rebuilt = common.validate_image(result)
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
    for index, value in enumerate(replacement):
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
        raise ValueError("marker bytes did not all change")
    return result, changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("description", type=Path)
    parser.add_argument("--stock", required=True, type=Path)
    args = parser.parse_args()
    try:
        description = json.loads(args.description.read_text(encoding="utf-8"))
        workspace_build = (ROOT / "build").resolve()
        destination = (OUTPUT / "DCOLYMP" / "E0689999.BIN").resolve()
        if not workspace_build.is_relative_to(ROOT) or not destination.is_relative_to(workspace_build):
            raise ValueError("output must remain inside the workspace build folder")
        image, changed = build(description, args.stock.read_bytes())
        path = common.write_candidate(OUTPUT, image)
    except (OSError, ValueError, container.ContainerError) as error:
        parser.exit(1, f"build failed: {error}\n")
    print(f"EXPERIMENTAL - NOT FOR FLASHING: {path}")
    print(f"sha256 {common.digest(image)}")
    print("changed file offsets: " + ", ".join(hex(offset) for offset in changed))


if __name__ == "__main__":
    main()
