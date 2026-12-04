"""Tests for the E-P1 dense synthetic RAW layout."""

import unittest

import numpy as np

import make_dense


class DenseLayoutTests(unittest.TestCase):
    def test_positions_and_holdout_are_distinct(self):
        pos, rgb, kind, markers = make_dense.layout()
        self.assertEqual(len(pos) + len(markers), make_dense.ROWS * make_dense.COLS)
        self.assertEqual(len(set(map(tuple, np.concatenate((pos, markers))))), 2400)
        training = set(map(tuple, rgb[kind != 4]))
        holdout = set(map(tuple, rgb[kind == 4]))
        self.assertEqual(len(holdout), 100)
        self.assertFalse(training & holdout)
        pos2, rgb2, kind2, markers2 = make_dense.layout()
        for actual, expected in zip((pos, rgb, kind, markers), (pos2, rgb2, kind2, markers2)):
            np.testing.assert_array_equal(actual, expected)

    def test_raw_bayer_and_markers_match_layout(self):
        pos, rgb, _, markers = make_dense.layout()
        image = make_dense.raw_image(pos, rgb, markers)
        for i in (0, len(pos) // 2, len(pos) - 1):
            row, col = pos[i]
            red, green, blue = rgb[i]
            y, x = make_dense.Y0 + row * make_dense.PATCH, make_dense.X0 + col * make_dense.PATCH
            np.testing.assert_array_equal(image[y:y + 2, x:x + 2],
                                          [[64 + red, 64 + green], [65 + green, 65 + blue]])
        row, col = markers[0]
        y, x = make_dense.Y0 + row * make_dense.PATCH, make_dense.X0 + col * make_dense.PATCH
        np.testing.assert_array_equal(image[y:y + 2, x:x + 2], [[1664, 1664], [1665, 1665]])
        self.assertLessEqual(int(image.max()), 4093)

    def test_invalid_donor_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "donor format"):
            make_dense.replace_strip(b"not an ORF", np.zeros(7, dtype=np.uint8))


if __name__ == "__main__":
    unittest.main()
