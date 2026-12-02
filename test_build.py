"""Tests for build.py. Set EP1_STOCK=/path/to/OLY_E_068_1402_0000_0000.BIN to also build from the real file."""

import os
import struct
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import build
import container as c

MARKER = 0x1DC652
IBIS = 0x2B8FE


def fixture():
    """Return a small four-block file with the stock instructions at both edit places, and its layout."""
    lengths = (0x1DC680, 16, 16, 16)
    blocks, layout = [], []
    offset = 0
    for index, length in enumerate(lengths):
        header = bytearray(32)
        header[:4] = b"OE\x06\x80"
        address = 0x40000000 + index * 0x100000
        struct.pack_into("<II", header, 8, address, length)
        struct.pack_into("<H", header, 16, 0x1402 if index == 0 else 0)
        struct.pack_into("<H", header, 20, 0x100 + index)
        payload = bytearray(length)
        if index == 0:
            start = MARKER - build.CONTEXT_BEFORE
            payload[start : start + len(build.CONTEXT)] = build.CONTEXT
            payload[IBIS - 1 : IBIS - 1 + len(build.SETTER)] = build.SETTER
        blocks.append(c.Block(offset, bytes(header), bytes(header[:28]) + bytes(4), bytes(payload), False))
        layout.append((offset, 0x100 + index, address, length))
        offset += 64 + length
    return c.serialize(c.Container(tuple(blocks), b"OM\x06\x80test")), tuple(layout)


def with_main_byte(data, position, value):
    image = c.parse(data)
    payload = bytearray(image.blocks[0].payload)
    payload[position] = value
    return c.serialize(image.with_payloads([bytes(payload), *(b.payload for b in image.blocks[1:])]))


class BuildTest(unittest.TestCase):
    def setUp(self):
        self.stock, layout = fixture()
        self.description = dict(build.DESCRIPTION, base_sha256=build.digest(self.stock))
        for name, value in (
            ("LAYOUT", layout),
            ("SIZE", len(self.stock)),
            ("TAIL_SIZE", 8),
            ("DESCRIPTION", self.description),
        ):
            change = patch.object(build, name, value)
            change.start()
            self.addCleanup(change.stop)

    def build_with_own_hash(self, data):
        description = dict(self.description, base_sha256=build.digest(data))
        with patch.object(build, "DESCRIPTION", description):
            return build.build(description, data)

    def test_only_the_two_edits_change(self):
        result, changed = build.build(self.description, self.stock)
        before, after = c.parse(self.stock), build.validate_image(result)
        expected = bytearray(before.blocks[0].payload)
        expected[IBIS] = 0
        expected[MARKER : MARKER + 3] = bytes.fromhex("2c3500")
        self.assertEqual(after.blocks[0].payload, bytes(expected))
        self.assertEqual(after.tail, before.tail)
        self.assertEqual([b.header for b in after.blocks], [b.header for b in before.blocks])
        self.assertEqual([b.payload for b in after.blocks[1:]], [b.payload for b in before.blocks[1:]])
        self.assertEqual([b.trailer for b in after.blocks[1:]], [b.trailer for b in before.blocks[1:]])
        self.assertLessEqual(len(changed), 8)

    def test_wrong_description_or_stock_hash_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "description"):
            build.build(dict(self.description, ibis_new="01"), self.stock)
        wrong = dict(self.description, base_sha256="0" * 64)
        with patch.object(build, "DESCRIPTION", wrong), self.assertRaisesRegex(ValueError, "SHA-256"):
            build.build(wrong, self.stock)

    def test_changed_instructions_are_rejected(self):
        for position, message in (
            (IBIS, "setter instructions"),
            (IBIS + 1, "setter instructions"),
            (MARKER, "body version instructions"),
            (MARKER - 1, "body version instructions"),
        ):
            with self.subTest(position=hex(position)), self.assertRaisesRegex(ValueError, message):
                self.build_with_own_hash(with_main_byte(self.stock, position, 0x55))

    def test_damaged_or_foreign_files_are_rejected(self):
        image = c.parse(self.stock)
        for index, block in enumerate(image.blocks):
            damaged = bytearray(self.stock)
            damaged[block.offset + 32 + 15] ^= 1
            with self.subTest(block=index), self.assertRaisesRegex(ValueError, "checksum"):
                build.validate_image(bytes(damaged))
        trailer = bytearray(image.blocks[1].trailer)
        trailer[4] ^= 1
        blocks = (image.blocks[0], replace(image.blocks[1], trailer=bytes(trailer)), *image.blocks[2:])
        altered = c.Container(blocks, image.tail)
        with self.assertRaisesRegex(ValueError, "header and trailer"):
            build.validate_image(c.serialize(altered))
        for field, value, message in ((2, b"\x10\x10", "model"), (16, b"\x01\x14", "build")):
            headers = [bytearray(b.header) for b in image.blocks]
            for header in headers:
                header[field : field + 2] = value
            blocks = tuple(
                replace(b, header=bytes(h), trailer=bytes(h[:28]) + b.trailer[28:])
                for b, h in zip(image.blocks, headers)
            )
            with self.subTest(field=message), self.assertRaisesRegex(ValueError, message):
                build.validate_image(c.serialize(c.Container(blocks, image.tail)))

    def test_output_name_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = build.write_candidate(root, b"example")
            self.assertEqual(path.relative_to(root).as_posix(), "DCOLYMP/E0689999.BIN")
            with self.assertRaises(FileExistsError):
                build.write_candidate(root, b"other")
            self.assertEqual(path.read_bytes(), b"example")

    def test_only_the_tested_output_is_accepted(self):
        result, _ = build.build(self.description, self.stock)
        with self.assertRaisesRegex(ValueError, "tested build"):
            build.check_tested(result)


@unittest.skipUnless(os.environ.get("EP1_STOCK"), "set EP1_STOCK to the stock file to run")
class RealStockTest(unittest.TestCase):
    def test_reproduces_the_tested_build(self):
        stock = Path(os.environ["EP1_STOCK"]).read_bytes()
        result, changed = build.build(build.DESCRIPTION, stock)
        build.check_tested(result)
        self.assertEqual(len(changed), 8)


if __name__ == "__main__":
    unittest.main()
