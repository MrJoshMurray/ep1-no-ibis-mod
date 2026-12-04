"""Exercise possible E-P1 Natural-mode selector inputs, not camera routing."""

import argparse
import hashlib
from pathlib import Path

import trace_curve
import omemu

MODE_MAP = 0x6F302FE8
INIT_SOURCE = 0x6F342000
INIT_DESTINATION = 0x601896E0
INIT_SIZE = 0x4660
CASES = (
    (0, 0, 0, 0x6F2FB774),
    (0, 0, 1, 0x6F2FB974),
    (0, 1, 0, 0x6F2FDF74),
    (0, 255, 0, 0x6F2FE174),
    (70, 0, 0, 0x6F2FE574),
)
OFFSET_CASES = (
    (-3, 0x6F2FCB74),
    (-2, 0x6F2FCD74),
    (-1, 0x6F2FCF74),
    (0, 0x6F2FB774),
    (1, 0x6F2FD174),
    (2, 0x6F2FD374),
)


def check(path):
    """Run selected hypothetical contexts through the stock selector."""
    block = path.read_bytes()
    if hashlib.sha256(block).hexdigest() != trace_curve.BLOCK_HASH:
        raise ValueError("decoded block does not match the recorded stock E-P1 image")
    mode = block[MODE_MAP - trace_curve.BASE + 2]
    if mode != 1:
        raise ValueError("picture-mode mapping differs from the recorded firmware")
    with trace_curve.SelectorEmu() as emu:
        emu.load(str(path))
        for offset in range(0, len(block), 65536):
            emu.write(trace_curve.BASE + offset, block[offset : offset + 65536])
        offset = INIT_SOURCE - trace_curve.BASE
        emu.write(INIT_DESTINATION, block[offset : offset + INIT_SIZE])
        for code, field31, flag, expected in CASES:
            context = bytearray(64)
            context[31], context[32], context[37], context[41] = field31, code, mode, flag
            emu.write(omemu.DATA, context)
            result = emu.call(
                trace_curve.SELECTOR, {"a0": omemu.DATA}, frame=(0xB0, 0x0C), trace=False
            )["regs"]["a0"]
            if result != expected:
                raise ValueError("selector output differs from the hypothetical case")
        for field30, expected in OFFSET_CASES:
            context = bytearray(64)
            context[30], context[37] = field30 & 0xFF, mode
            emu.write(omemu.DATA, context)
            result = emu.call(
                trace_curve.SELECTOR, {"a0": omemu.DATA}, frame=(0xB0, 0x0C), trace=False
            )["regs"]["a0"]
            if result != expected:
                raise ValueError("selector output differs from the inferred reset-data case")
    return len(CASES) + len(OFFSET_CASES)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("decoded_block", type=Path)
    args = parser.parse_args()
    print(f"Passed {check(args.decoded_block)} hypothetical selector cases.")
    print("Reset-data aliases are inferred; inputs are not established for the camera development.")


if __name__ == "__main__":
    main()
