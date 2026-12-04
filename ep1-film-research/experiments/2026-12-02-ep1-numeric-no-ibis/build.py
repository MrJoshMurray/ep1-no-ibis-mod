#!/usr/bin/env python3
"""Build the E-P1 numeric marker and stabilizer experiment."""

import argparse
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "ep1_numeric_common", ROOT / "experiments" / "2026-12-02-ep1-numeric-marker" / "build.py"
)
numeric = importlib.util.module_from_spec(spec)
spec.loader.exec_module(numeric)
common = numeric.common
container = numeric.container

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
OUTPUT = ROOT / "build" / "ep1-numeric-no-ibis-experimental"


def build(description, stock):
    if description != DESCRIPTION:
        raise ValueError("build description does not match the E-P1 combined experiment")
    if common.digest(stock) != description["base_sha256"]:
        raise ValueError("stock SHA-256 does not match the build description")
    original = common.validate_image(stock)
    marker_image, _ = numeric.build(numeric.DESCRIPTION, stock)
    marker = common.validate_image(marker_image)
    offset = int(description["ibis_offset"], 0)
    payloads = [bytearray(block.payload) for block in marker.blocks]
    if payloads[0][offset - 1 : offset - 1 + len(common.SETTER)] != common.SETTER:
        raise ValueError("E-P1 setter instructions differ from the expected bytes")
    expected = bytes.fromhex(description["ibis_expect"])
    replacement = bytes.fromhex(description["ibis_new"])
    if payloads[0][offset : offset + len(expected)] != expected or len(expected) != len(replacement):
        raise ValueError("invalid stabilizer instruction")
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
    expected_file = bytearray(stock)
    payload_positions = set()
    for patch_offset, data in (
        (int(description["marker_offset"], 0), bytes.fromhex(description["marker_new"])),
        (offset, replacement),
    ):
        for index, value in enumerate(data):
            row, lane = divmod(patch_offset + index, container.ROW)
            pos = container.HEADER_SIZE + row * container.ROW + container.LANES[lane]
            expected_file[pos] = value ^ 0xFF
            payload_positions.add(pos)
    checksum_start = container.HEADER_SIZE + len(original.blocks[0].payload) + 28
    expected_file[checksum_start : checksum_start + 4] = rebuilt.blocks[0].trailer[28:]
    if result != bytes(expected_file):
        raise ValueError("unexpected encoded file changes")
    changed = [i for i, (before, after) in enumerate(zip(stock, result)) if before != after]
    if not payload_positions.issubset(changed):
        raise ValueError("not all patch bytes changed")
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
    print(f"EXPERIMENTAL: {path}")
    print(f"sha256 {common.digest(image)}")
    print("changed file offsets: " + ", ".join(hex(offset) for offset in changed))


if __name__ == "__main__":
    main()
