"""Tests for dense-grid measurement quality checks."""

import subprocess
import sys
import unittest
from pathlib import Path

import numpy as np

import read_dense


class DenseReaderTests(unittest.TestCase):
    def test_isolated_cli_imports(self):
        result = subprocess.run(
            [sys.executable, "-I", str(Path(read_dense.__file__)), "--help"],
            capture_output=True, text=True, check=True,
        )
        self.assertIn("layout", result.stdout)

    def test_quality_flags_boundary_and_keeps_uniform_patch(self):
        image = np.zeros((64, 128, 3), dtype=np.uint8)
        image[:, 32:64] = [50, 100, 150]
        image[:, 64:] = [200, 150, 100]
        med, spread, difference, good = read_dense.measure_grid(
            image, np.array([[48, 32], [64, 32]])
        )
        np.testing.assert_array_equal(med[0], [50, 100, 150])
        self.assertEqual(good.tolist(), [True, False])
        self.assertGreater(difference[1], 3)
        self.assertGreater(spread[1], 4)

    def test_out_of_bounds_window_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "outside"):
            read_dense.measure_grid(np.zeros((32, 32, 3)), np.array([[3, 3]]))

    def test_repeated_cube_disagreement_is_rejected(self):
        rgb = np.repeat(np.arange(343)[:, None], 3, axis=1)
        rgb = np.repeat(rgb, 5, axis=0)
        kind = np.full(len(rgb), 2)
        measured = rgb.copy().astype(float)
        good = np.ones(len(rgb), dtype=bool)
        self.assertEqual(read_dense.verify_repeats(rgb, kind, measured, good), 0)
        measured[0] += 10
        with self.assertRaisesRegex(ValueError, "do not agree"):
            read_dense.verify_repeats(rgb, kind, measured, good)


if __name__ == "__main__":
    unittest.main()
