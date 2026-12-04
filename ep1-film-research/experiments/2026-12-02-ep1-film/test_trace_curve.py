"""Tests for the isolated E-P1 curve trace inputs."""

import tempfile
import unittest
from pathlib import Path

import trace_curve
import trace_natural
import trace_upload
import probe_table


class CurveTraceTests(unittest.TestCase):
    def test_refuses_unrecognized_block_before_emulation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "block.bin"
            path.write_bytes(b"not the recorded E-P1 firmware")
            with self.assertRaisesRegex(ValueError, "recorded stock E-P1"):
                trace_curve.check(path)
            with self.assertRaisesRegex(ValueError, "recorded stock E-P1"):
                trace_upload.check(path)
            with self.assertRaisesRegex(ValueError, "recorded stock E-P1"):
                trace_natural.check(path)
            with self.assertRaisesRegex(ValueError, "recorded stock E-P1"):
                probe_table.check(path)

    def test_table_read_rejects_out_of_range(self):
        with self.assertRaisesRegex(ValueError, "outside"):
            trace_curve.halfwords(b"\x00\x00", trace_curve.BASE + 1, 1)

    def test_perturbation_preserves_range_and_rejects_invalid_input(self):
        source = tuple(round(index * 1023 / 255) for index in range(256))
        result = probe_table.perturb(source)
        self.assertEqual((result[0], result[-1]), (0, 767))
        self.assertTrue(all(left <= right for left, right in zip(result, result[1:])))
        for invalid in (source[:-1], (*source[:-1], 1024), (-1, *source[1:])):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "10-bit"):
                probe_table.perturb(invalid)


if __name__ == "__main__":
    unittest.main()
