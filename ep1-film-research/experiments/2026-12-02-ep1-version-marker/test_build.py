"""Focused tests for the E-P1 display marker experiment."""

import importlib.util
import struct
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("ep1_marker_build", Path(__file__).with_name("build.py"))
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
c = builder.container


def fixture():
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
            start = 0x1DC652 - builder.CONTEXT_BEFORE
            payload[start : start + len(builder.CONTEXT)] = builder.CONTEXT
        blocks.append(c.Block(offset, bytes(header), bytes(header[:28]) + bytes(4), bytes(payload), False))
        layout.append((offset, 0x100 + index, address, length))
        offset += 64 + length
    return c.serialize(c.Container(tuple(blocks), b"OM\x06\x80test")), tuple(layout)


class MarkerBuildTest(unittest.TestCase):
    def setUp(self):
        self.stock, layout = fixture()
        self.description = dict(builder.DESCRIPTION, base_sha256=builder.common.digest(self.stock))
        for obj, name, value in (
            (builder.common, "LAYOUT", layout),
            (builder.common, "SIZE", len(self.stock)),
            (builder.common, "TAIL_SIZE", 8),
            (builder, "DESCRIPTION", self.description),
        ):
            change = patch.object(obj, name, value)
            change.start()
            self.addCleanup(change.stop)

    def test_only_marker_and_checksum_change(self):
        result, changed = builder.build(self.description, self.stock)
        before, after = c.parse(self.stock), builder.common.validate_image(result)
        expected = bytearray(before.blocks[0].payload)
        expected[0x1DC652:0x1DC655] = bytes.fromhex("2c4500")
        self.assertEqual(after.blocks[0].payload, bytes(expected))
        self.assertEqual(after.tail, before.tail)
        self.assertEqual([b.header for b in after.blocks], [b.header for b in before.blocks])
        self.assertEqual([b.payload for b in after.blocks[1:]], [b.payload for b in before.blocks[1:]])
        self.assertTrue(changed)

    def test_description_hash_and_context_are_checked(self):
        with self.assertRaisesRegex(ValueError, "description"):
            builder.build(dict(self.description, new="800000"), self.stock)
        wrong_hash = dict(self.description, base_sha256="0" * 64)
        with patch.object(builder, "DESCRIPTION", wrong_hash), self.assertRaisesRegex(ValueError, "SHA-256"):
            builder.build(wrong_hash, self.stock)
        image = c.parse(self.stock)
        payload = bytearray(image.blocks[0].payload)
        payload[0x1DC652] ^= 1
        modified = c.serialize(image.with_payloads([bytes(payload), *(b.payload for b in image.blocks[1:])]))
        description = dict(self.description, base_sha256=builder.common.digest(modified))
        with patch.object(builder, "DESCRIPTION", description), self.assertRaisesRegex(ValueError, "instructions"):
            builder.build(description, modified)

    def test_all_checksums_and_trailer_are_checked(self):
        image = c.parse(self.stock)
        for index, block in enumerate(image.blocks):
            damaged = bytearray(self.stock)
            damaged[block.offset + 32 + 15] ^= 1
            with self.subTest(block=index), self.assertRaisesRegex(ValueError, "checksum"):
                builder.build(self.description, bytes(damaged))
        trailer = bytearray(image.blocks[1].trailer)
        trailer[4] ^= 1
        altered = replace(image.blocks[1], trailer=bytes(trailer))
        damaged = c.serialize(c.Container((image.blocks[0], altered, *image.blocks[2:]), image.tail))
        with self.assertRaisesRegex(ValueError, "header and trailer"):
            builder.build(self.description, damaged)

    def test_output_name_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = builder.common.write_candidate(root, b"example")
            self.assertEqual(path.relative_to(root).as_posix(), "DCOLYMP/E0689999.BIN")
            with self.assertRaises(FileExistsError):
                builder.common.write_candidate(root, b"other")


if __name__ == "__main__":
    unittest.main()
