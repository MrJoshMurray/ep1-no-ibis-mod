"""Focused tests for E-P1 probe reading and shared patch sampling."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "2026-11-09-film-portra"))
import read_mock
import read_probe
from patch_sampling import sample_windows


class SamplingTests(unittest.TestCase):
    def test_median_spread_and_out_of_bounds(self):
        image = np.zeros((10, 10, 3), dtype=np.uint8)
        image[3:7, 3:7] = [10, 20, 30]
        image[3, 3] = [20, 20, 30]
        med, spread = sample_windows(image, [[5, 5], [0, 0]], 2)
        np.testing.assert_array_equal(med[0], [10, 20, 30])
        self.assertGreater(spread[0], 0)
        self.assertTrue(np.isnan(med[1]).all())
        self.assertTrue(np.isnan(spread[1]))
        with self.assertRaises(ValueError):
            sample_windows(image, [[float("nan"), 1]], 2)

    def test_existing_reader_keeps_original_window_behavior(self):
        image = np.zeros((read_mock.JH, read_mock.JW, 3), dtype=np.uint8)
        image[90:110, 90:110] = [7, 23, 100]
        layout = {"pos": np.array([[0, 0], [0, 1], [0, -1]])}
        actual = read_mock.sample(image, lambda x, y: (x, y), layout, 100, 66, 58)
        pos = layout["pos"]
        x = 66 - read_mock.OX + pos[:, 1] * 100 + 50 - 0.5
        y = 58 - read_mock.OY + pos[:, 0] * 100 + 50 - 0.5
        expected = np.full((len(pos), 3), np.nan)
        spread = np.full(len(pos), np.nan)
        for i, (cx, cy) in enumerate(zip(np.round(x).astype(int), np.round(y).astype(int))):
            if cx - 10 < 0 or cy - 10 < 0 or cx + 10 > read_mock.JW or cy + 10 > read_mock.JH:
                continue
            window = image[cy - 10:cy + 10, cx - 10:cx + 10].reshape(-1, 3).astype(float)
            expected[i], spread[i] = np.median(window, 0), window.std(0).max()
        np.testing.assert_array_equal(actual[0], expected)
        np.testing.assert_array_equal(actual[1], spread)

    def test_refuses_nearby_windows_from_different_patches(self):
        image = np.full((500, 500, 3), 50, dtype=np.uint8)
        xy = np.array([[250.0, 250.0]])
        median, _ = read_probe.measure_windows(image, xy)
        np.testing.assert_array_equal(median, [[50, 50, 50]])
        image[:, 320:] = 100
        with self.assertRaisesRegex(ValueError, "nearby windows"):
            read_probe.measure_windows(image, xy)


class MetadataTests(unittest.TestCase):
    def setUp(self):
        self.record = {
            "Model": "E-P1", "ImageWidth": 4032, "ImageHeight": 2688,
            "Orientation": 1, "PictureMode": "2 2", "WhiteBalance2": 18,
            "ArtFilter": "0 0 0 0", "WB_RBLevels": "468 358 258 256",
            "ColorMatrix": "346 -76 -14 -28 332 -48 -2 -60 318",
        }

    def read(self):
        result = subprocess.CompletedProcess([], 0, stdout=json.dumps([self.record]), stderr="")
        with mock.patch.object(read_probe.subprocess, "run", return_value=result):
            return read_probe.metadata_for(Path("probe.jpg"), "exiftool")

    def test_preserves_unscaled_camera_values(self):
        data = self.read()
        self.assertEqual(data["wb_rb_levels"], [468, 358, 258, 256])
        self.assertEqual(data["color_matrix"][:3], [346, -76, -14])

    def test_refuses_missing_or_malformed_camera_data(self):
        del self.record["WB_RBLevels"]
        with self.assertRaisesRegex(ValueError, "missing EXIF field WB_RBLevels"):
            self.read()
        self.record["WB_RBLevels"] = "468 358"
        with self.assertRaisesRegex(ValueError, "expected 4"):
            self.read()
        self.record["WB_RBLevels"] = "468 358 258 256"
        self.record["Orientation"] = 6
        with self.assertRaisesRegex(ValueError, "orientation"):
            self.read()

    def test_refuses_an_unrelated_input(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "image.jpg"
            path.write_bytes(b"not the recorded probe")
            with self.assertRaisesRegex(ValueError, "hash does not match"):
                read_probe.check_hash(path, "natural")


if __name__ == "__main__":
    unittest.main()
