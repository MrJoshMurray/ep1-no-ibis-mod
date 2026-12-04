"""Tests for held-out dense-grid interpolation."""

import unittest

import numpy as np

from check_dense import interpolate


class DenseInterpolationTests(unittest.TestCase):
    def test_linear_cube_and_boundary(self):
        levels = np.array([0, 10])
        cube = np.array([[[[r, g, b] for b in levels] for g in levels] for r in levels])
        points = np.array([[2, 4, 6], [0, 0, 0], [10, 10, 10]])
        np.testing.assert_allclose(interpolate(levels, cube, points), points)

    def test_outside_cube_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "extrapolate"):
            interpolate(np.array([0, 10]), np.zeros((2, 2, 2, 3)), np.array([[11, 0, 0]]))


if __name__ == "__main__":
    unittest.main()
