"""Check an E-P1 curve selector in the isolated E101 MN103 CPU emulator."""

import argparse
import hashlib
import os
import struct
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "emulator"))
import omemu

BASE = 0x6F191420
BLOCK_HASH = "e9530ead9854f41c959952d2ea9a849adbad5d21ad5014b898f86378bbc0d63d"
SELECTOR = 0x6F1FA4C6
COMPOSED = 0x601F6898
CURVES = {70: 0x6F2FE574, 79: 0x6F2FE574, 71: 0x6F2FE774, 72: 0x6F2FE974}
TRANSFORMS = (0x6F2FF586, 0x6F2FFD86, 0x6F300586)
THRESHOLDS = (2816, 3072, 3328)


class SelectorEmu(omemu.Emu):
    """Use om-emu's protocol with a URL-safe debug entry point."""

    def __init__(self):
        js = (
            'import {pathToFileURL} from "node:url";'
            'const u=pathToFileURL(process.cwd()+"/emu/bin/debug.mjs");'
            'process.argv=[process.execPath,u.pathname,"--serve"];await import(u.href);'
        )
        self.p = subprocess.Popen(
            [omemu.NODE, "--input-type=module", "-e", js],
            cwd=omemu.OM_EMU_DIR, env=dict(os.environ, OM_EMU_MODEL="E101"),
            text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        self.n = 0
        self.insn_limit = 5_000_000
        self.image = None


def halfwords(block, address, count):
    """Read little-endian values at the E-P1 runtime address."""
    offset = address - BASE
    if offset < 0 or offset + 2 * count > len(block):
        raise ValueError("table lies outside decoded block")
    return struct.unpack_from(f"<{count}H", block, offset)


def check(block_path):
    """Compare CPU selector results and all composed values with the decoded tables."""
    block = block_path.read_bytes()
    if hashlib.sha256(block).hexdigest() != BLOCK_HASH:
        raise ValueError("decoded block does not match the recorded stock E-P1 image")
    if halfwords(block, 0x6F2FF574, 9) != THRESHOLDS * 3:
        raise ValueError("stage thresholds differ from the recorded firmware")
    transforms = [halfwords(block, address, 1024) for address in TRANSFORMS]
    if any(max(halfwords(block, addr, 256)) >= 1024 for addr in CURVES.values()):
        raise ValueError("a curve indexes outside the transformation tables")
    cases = 0
    with SelectorEmu() as emu:
        emu.load(str(block_path))
        for offset in range(0, len(block), 65536):
            emu.write(BASE + offset, block[offset:offset + 65536])
        for code, address in CURVES.items():
            curve = halfwords(block, address, 256)
            for mode in (0, 1, 2, 4):
                for value in (0, 2815, 2816, 3071, 3072, 3327, 3328):
                    context = bytearray(64)
                    struct.pack_into("<H", context, 24, value)
                    context[32], context[34] = code, mode
                    emu.write(omemu.DATA, context)
                    result = emu.call(
                        SELECTOR, {"a0": omemu.DATA}, frame=(0xB0, 0x0C), trace=False
                    )["regs"]["a0"]
                    if value < THRESHOLDS[0]:
                        if result != address:
                            raise ValueError(f"unexpected pointer for code {code}, mode {mode}, value {value}")
                    else:
                        index = sum(value >= threshold for threshold in THRESHOLDS) - 1
                        expected = tuple(transforms[index][v] for v in curve)
                        if result != COMPOSED or struct.unpack("<256H", emu.read(result, 512)) != expected:
                            raise ValueError(f"unexpected composed curve for code {code}, mode {mode}, value {value}")
                    cases += 1
    return cases, transforms[0] == transforms[1] == transforms[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("decoded_block", type=Path)
    args = parser.parse_args()
    cases, identical = check(args.decoded_block)
    print(f"Passed {cases} selector cases; transformation tables identical: {identical}")
    print("Isolated CPU execution only; this does not validate camera behavior.")


if __name__ == "__main__":
    main()
