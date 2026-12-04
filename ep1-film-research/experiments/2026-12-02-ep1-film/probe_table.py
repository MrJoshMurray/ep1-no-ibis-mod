"""Exercise a one-table E-P1 perturbation in isolated emulator memory."""

import argparse
import hashlib
import struct
from pathlib import Path

import trace_curve
import trace_upload
import omemu

TARGET = trace_curve.CURVES[70]


def perturb(values):
    """Reduce table outputs while keeping their 10-bit range."""
    if len(values) != 256 or any(value < 0 or value > 1023 for value in values):
        raise ValueError("expected 256 values in the 10-bit range")
    return tuple(value * 3 // 4 for value in values)


def check(path):
    """Check selected, composed and uploaded values without producing firmware."""
    block = path.read_bytes()
    if hashlib.sha256(block).hexdigest() != trace_curve.BLOCK_HASH:
        raise ValueError("decoded block does not match the recorded stock E-P1 image")
    original = trace_curve.halfwords(block, TARGET, 256)
    modified = perturb(original)
    transform = trace_curve.halfwords(block, trace_curve.TRANSFORMS[0], 1024)
    if original == modified:
        raise ValueError("the proposed table would not change")

    with trace_curve.SelectorEmu() as emu:
        emu.load(str(path))
        for offset in range(0, len(block), 65536):
            emu.write(trace_curve.BASE + offset, block[offset : offset + 65536])
        instruction, address = trace_upload.RELOCATIONS[0]
        if block[instruction - trace_curve.BASE : instruction - trace_curve.BASE + 6] != (
            b"\xfc\xdc" + struct.pack("<I", address)
        ):
            raise ValueError("unexpected upload instruction")
        emu.write(instruction + 2, struct.pack("<I", trace_upload.DESTINATIONS[0]))
        emu.write(TARGET, struct.pack("<256H", *modified))

        for code in (70, 79):
            for value in (0, 2816):
                context = bytearray(64)
                struct.pack_into("<H", context, 24, value)
                context[32] = code
                emu.write(omemu.DATA, context)
                pointer = emu.call(
                    trace_curve.SELECTOR, {"a0": omemu.DATA}, frame=(0xB0, 0x0C), trace=False
                )["regs"]["a0"]
                expected_pointer = TARGET if value == 0 else trace_curve.COMPOSED
                expected = modified if value == 0 else tuple(transform[v] for v in modified)
                if pointer != expected_pointer or struct.unpack("<256H", emu.read(pointer, 512)) != expected:
                    raise ValueError("selector output does not match the proposed perturbation")
                emu.write(trace_upload.CACHED, bytes(8))
                emu.write(trace_upload.POINTERS, struct.pack("<II", pointer, 0))
                emu.write(trace_upload.DESTINATIONS[0], trace_upload.SENTINEL)
                emu.call(trace_upload.UPLOAD, frame=(0xC0, 0x08), trace=False)
                if emu.read(trace_upload.DESTINATIONS[0], 1024) != trace_upload.words(expected):
                    raise ValueError("uploaded values differ from the selected table")

        context = bytearray(64)
        context[32] = 71
        emu.write(omemu.DATA, context)
        pointer = emu.call(
            trace_curve.SELECTOR, {"a0": omemu.DATA}, frame=(0xB0, 0x0C), trace=False
        )["regs"]["a0"]
        if pointer != trace_curve.CURVES[71]:
            raise ValueError("control selector returned an unexpected table")
        if emu.read(pointer, 512) != block[pointer - trace_curve.BASE : pointer - trace_curve.BASE + 512]:
            raise ValueError("control table changed")
    return sum(a != b for a, b in zip(original, modified))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("decoded_block", type=Path)
    args = parser.parse_args()
    changed = check(args.decoded_block)
    print(f"Passed selector and redirected-upload checks; {changed} of 256 entries changed.")
    print("Emulator memory only: no firmware image, ISP, E-P1 boot or camera test.")


if __name__ == "__main__":
    main()
