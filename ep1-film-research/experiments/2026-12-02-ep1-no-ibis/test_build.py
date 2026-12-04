"""Focused tests for the isolated E-P1 experiment builder."""

import importlib.util
import json
import struct
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("ep1_build", Path(__file__).with_name("build.py"))
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)
c = builder.container


def fixture():
    lengths = (0x2B910, 16, 16, 16)
    blocks = []
    layout = []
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
            pos = int(builder.DESCRIPTION["offset"], 0) - 1
            payload[pos : pos + len(builder.SETTER)] = builder.SETTER
        trailer = bytes(header[:28]) + bytes(4)
        blocks.append(c.Block(offset, bytes(header), trailer, bytes(payload), False))
        layout.append((offset, 0x100 + index, address, length))
        offset += 64 + length
    data = c.serialize(c.Container(tuple(blocks), b"OM\x06\x80test"))
    return data, tuple(layout)


class BuildTest(unittest.TestCase):
    def setUp(self):
        self.stock, layout = fixture()
        description = dict(builder.DESCRIPTION, base_sha256=builder.digest(self.stock))
        self.description = description
        for name, value in (
            ("LAYOUT", layout),
            ("SIZE", len(self.stock)),
            ("TAIL_SIZE", 8),
            ("DESCRIPTION", description),
        ):
            change = patch.object(builder, name, value)
            change.start()
            self.addCleanup(change.stop)

    def test_build_changes_only_the_setter_and_checksum(self):
        result, changed = builder.build(self.description, self.stock)
        before, after = c.parse(self.stock), builder.validate_image(result)
        self.assertEqual(len(after.blocks), 4)
        self.assertEqual(after.tail, before.tail)
        self.assertEqual(after.blocks[0].payload[0x2B8FE], 0)
        payload = bytearray(before.blocks[0].payload)
        payload[0x2B8FE] = 0
        self.assertEqual(after.blocks[0].payload, bytes(payload))
        self.assertEqual([b.payload for b in after.blocks[1:]], [b.payload for b in before.blocks[1:]])
        self.assertTrue(changed)

    def test_wrong_model_or_version_rejected(self):
        original = c.parse(self.stock)
        for index, value in ((2, b"\x10\x10"), (16, b"\x00\x16")):
            header = bytearray(original.blocks[0].header)
            header[index : index + 2] = value
            trailer = bytes(header[:28]) + original.blocks[0].trailer[28:]
            block = replace(original.blocks[0], header=bytes(header), trailer=trailer)
            changed = c.serialize(c.Container((block, *original.blocks[1:]), original.tail))
            with self.subTest(index=index), self.assertRaises(ValueError):
                builder.validate_image(changed)

    def test_checksum_and_trailer_are_checked(self):
        original = c.parse(self.stock)
        for index, block in enumerate(original.blocks):
            damaged = bytearray(self.stock)
            damaged[block.offset + 32 + 15] ^= 1
            with self.subTest(block=index), self.assertRaisesRegex(ValueError, "checksum"):
                builder.validate_image(bytes(damaged))
        trailer = bytearray(original.blocks[1].trailer)
        trailer[4] ^= 1
        block = replace(original.blocks[1], trailer=bytes(trailer))
        changed = c.serialize(c.Container((original.blocks[0], block, *original.blocks[2:]), original.tail))
        with self.assertRaisesRegex(ValueError, "header and trailer"):
            builder.validate_image(changed)

    def test_wrong_base_or_setter_is_rejected(self):
        description = dict(self.description, base_sha256="0" * 64)
        with patch.object(builder, "DESCRIPTION", description):
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                builder.build(description, self.stock)
        image = c.parse(self.stock)
        payload = bytearray(image.blocks[0].payload)
        payload[0x2B8FE] = 2
        stock = c.serialize(image.with_payloads([bytes(payload), *(b.payload for b in image.blocks[1:])]))
        description = dict(self.description, base_sha256=builder.digest(stock))
        with patch.object(builder, "DESCRIPTION", description):
            with self.assertRaisesRegex(ValueError, "setter instructions"):
                builder.build(description, stock)

    def test_description_and_output_name(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            description = root / "build.json"
            description.write_text(json.dumps(self.description), encoding="utf-8")
            self.assertEqual(builder.read_description(description), self.description)
            description.write_text("{}", encoding="utf-8")
            with self.assertRaises(ValueError):
                builder.read_description(description)
            target = builder.write_candidate(root, b"example")
            self.assertEqual(target.relative_to(root).as_posix(), "DCOLYMP/E0689999.BIN")
            self.assertEqual(target.read_bytes(), b"example")
            with self.assertRaises(FileExistsError):
                builder.write_candidate(root, b"other")


if __name__ == "__main__":
    unittest.main()
