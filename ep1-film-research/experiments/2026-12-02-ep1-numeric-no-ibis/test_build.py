"""Focused tests for the combined E-P1 experiment."""

import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("ep1_combined_build", Path(__file__).with_name("build.py"))
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
test_spec = importlib.util.spec_from_file_location(
    "ep1_marker_test", builder.ROOT / "experiments" / "2026-12-02-ep1-version-marker" / "test_build.py"
)
prior_tests = importlib.util.module_from_spec(test_spec)
test_spec.loader.exec_module(prior_tests)
c = builder.container


class CombinedBuildTest(unittest.TestCase):
    def setUp(self):
        stock, layout = prior_tests.fixture()
        image = c.parse(stock)
        payload = bytearray(image.blocks[0].payload)
        payload[0x2B8FD : 0x2B8FD + len(builder.common.SETTER)] = builder.common.SETTER
        self.stock = c.serialize(image.with_payloads([bytes(payload), *(b.payload for b in image.blocks[1:])]))
        sha = builder.common.digest(self.stock)
        self.description = dict(builder.DESCRIPTION, base_sha256=sha)
        numeric_description = dict(builder.numeric.DESCRIPTION, base_sha256=sha)
        for obj, name, value in (
            (builder.common, "LAYOUT", layout),
            (builder.common, "SIZE", len(self.stock)),
            (builder.common, "TAIL_SIZE", 8),
            (builder, "DESCRIPTION", self.description),
            (builder.numeric, "DESCRIPTION", numeric_description),
        ):
            change = patch.object(obj, name, value)
            change.start()
            self.addCleanup(change.stop)

    def test_exact_two_edits_and_metadata(self):
        result, changed = builder.build(self.description, self.stock)
        before, after = c.parse(self.stock), builder.common.validate_image(result)
        expected = bytearray(before.blocks[0].payload)
        expected[0x2B8FE] = 0
        expected[0x1DC652:0x1DC655] = bytes.fromhex("2c3500")
        self.assertEqual(after.blocks[0].payload, bytes(expected))
        self.assertEqual(after.tail, before.tail)
        self.assertEqual([b.header for b in after.blocks], [b.header for b in before.blocks])
        self.assertEqual([b.payload for b in after.blocks[1:]], [b.payload for b in before.blocks[1:]])
        self.assertTrue(changed)

    def test_wrong_description_hash_or_setter_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "description"):
            builder.build(dict(self.description, ibis_new="01"), self.stock)
        wrong_hash = dict(self.description, base_sha256="0" * 64)
        with patch.object(builder, "DESCRIPTION", wrong_hash), self.assertRaisesRegex(ValueError, "SHA-256"):
            builder.build(wrong_hash, self.stock)
        image = c.parse(self.stock)
        payload = bytearray(image.blocks[0].payload)
        payload[0x2B8FE] = 2
        modified = c.serialize(image.with_payloads([bytes(payload), *(b.payload for b in image.blocks[1:])]))
        sha = builder.common.digest(modified)
        desc = dict(self.description, base_sha256=sha)
        num_desc = dict(builder.numeric.DESCRIPTION, base_sha256=sha)
        with patch.object(builder, "DESCRIPTION", desc), patch.object(builder.numeric, "DESCRIPTION", num_desc):
            with self.assertRaisesRegex(ValueError, "setter instructions"):
                builder.build(desc, modified)

    def test_refuses_damage_to_each_block(self):
        for index, block in enumerate(c.parse(self.stock).blocks):
            damaged = bytearray(self.stock)
            damaged[block.offset + 32 + 15] ^= 1
            with self.subTest(block=index), self.assertRaisesRegex(ValueError, "SHA-256"):
                builder.build(self.description, bytes(damaged))


if __name__ == "__main__":
    unittest.main()
