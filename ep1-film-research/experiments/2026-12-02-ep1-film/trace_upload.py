"""Check E-P1 curve uploads with MMIO redirected to emulator scratch RAM."""

import argparse
import hashlib
import struct
from pathlib import Path

import trace_curve
import omemu

UPLOAD = 0x6F1F47FA
POINTERS = 0x601F4EE0
CACHED = 0x60189FE0
DESTINATIONS = (omemu.DATA + 0x10000, omemu.DATA + 0x11000)
RELOCATIONS = ((0x6F1F4829, 0x9B610000), (0x6F1F4868, 0x9B612800))
SECOND_BUFFER = 0x601F6698
SENTINEL = bytes.fromhex("a5" * 1024)


def words(values):
    """Encode the values as the upload routine writes them."""
    return struct.pack("<256I", *values)


def check(block_path):
    """Check upload and pointer-cache behavior, without emulating the ISP."""
    block = block_path.read_bytes()
    if hashlib.sha256(block).hexdigest() != trace_curve.BLOCK_HASH:
        raise ValueError("decoded block does not match the recorded stock E-P1 image")
    curves = [
        trace_curve.halfwords(block, trace_curve.CURVES[70], 256),
        trace_curve.halfwords(block, trace_curve.CURVES[71], 256),
    ]
    with trace_curve.SelectorEmu() as emu:
        emu.load(str(block_path))
        for offset in range(0, len(block), 65536):
            emu.write(trace_curve.BASE + offset, block[offset : offset + 65536])
        for (instruction, original), destination in zip(RELOCATIONS, DESTINATIONS):
            offset = instruction - trace_curve.BASE
            expected = b"\xfc\xdc" + struct.pack("<I", original)
            if block[offset : offset + 6] != expected:
                raise ValueError("unexpected upload instruction")
            emu.write(instruction + 2, struct.pack("<I", destination))

        def run(pointers):
            emu.write(POINTERS, struct.pack("<II", *pointers))
            for destination in DESTINATIONS:
                emu.write(destination, SENTINEL)
            emu.call(UPLOAD, frame=(0xC0, 0x08), trace=False)
            return tuple(emu.read(address, 1024) for address in DESTINATIONS)

        emu.write(CACHED, bytes(8))
        if run((0, 0)) != (SENTINEL, SENTINEL):
            raise ValueError("null pointers wrote to a destination")
        pointers = (trace_curve.CURVES[70], trace_curve.CURVES[71])
        if run(pointers) != tuple(map(words, curves)):
            raise ValueError("uploaded words differ from source tables")
        if run(pointers) != (SENTINEL, SENTINEL):
            raise ValueError("unchanged stock pointers unexpectedly reloaded")

        generated = (tuple(range(256)), tuple(range(512, 768)))
        pointers = (trace_curve.COMPOSED, SECOND_BUFFER)
        for pointer, values in zip(pointers, generated):
            emu.write(pointer, struct.pack("<256H", *values))
        if run(pointers) != tuple(map(words, generated)):
            raise ValueError("generated table upload differs from source")
        changed = tuple(tuple(reversed(values)) for values in generated)
        for pointer, values in zip(pointers, changed):
            emu.write(pointer, struct.pack("<256H", *values))
        if run(pointers) != tuple(map(words, changed)):
            raise ValueError("same generated pointers were not reloaded")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("decoded_block", type=Path)
    args = parser.parse_args()
    check(args.decoded_block)
    print("Passed null, stock upload, cache skip and generated-buffer reload checks.")
    print("Two MMIO destinations were redirected in emulator memory; no ISP was emulated.")


if __name__ == "__main__":
    main()
