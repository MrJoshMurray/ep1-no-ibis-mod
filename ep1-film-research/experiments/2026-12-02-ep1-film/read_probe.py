"""Read the two camera-developed JPEGs from the E-P1 24-block probe."""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import rawpy
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "2026-11-09-film-portra"))
from patch_sampling import sample_windows

EXPECTED_HASHES = {
    "raw": "78b3dcc05fd82a7de312a73b79b0cf9be845d84ce7201bd64251ed7092265268",
    "natural": "388012e156da87be21127446e3336abb13c8181ea1e6ecdbe24171e7f19ed07c",
    "pop_art": "1cf7e95b06a075d8ea9079e6d0b5c1fd06bf5633f9cc8aaca9b4c9cc5f5adc77",
}


def check_hash(path, kind):
    """Refuse inputs other than the recorded synthetic probe."""
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    if sha != EXPECTED_HASHES[kind]:
        raise ValueError(f"{kind}: hash does not match the recorded probe")
    return sha


def read_raw(path):
    """Read the four Bayer values at each synthetic patch center."""
    sha = check_hash(path, "raw")
    with rawpy.imread(str(path)) as raw:
        if raw.raw_image.shape != (3084, 4100) or raw.raw_pattern.tolist() != [[0, 1], [3, 2]]:
            raise ValueError("unexpected E-P1 raw dimensions or Bayer pattern")
        values = []
        for row in range(4):
            for col in range(6):
                y, x = 42 + row * 750 + 374, 50 + col * 666 + 332
                values.append(raw.raw_image[y:y + 2, x:x + 2].tolist())
    return {"sha256": sha, "bayer_2x2": values}


def numbers(metadata, name, count):
    """Read an unscaled, fixed-length numeric Olympus EXIF field."""
    if name not in metadata:
        raise ValueError(f"missing EXIF field {name}")
    try:
        values = [float(value) for value in str(metadata[name]).split()]
    except ValueError as exc:
        raise ValueError(f"invalid EXIF field {name}") from exc
    if len(values) != count or not np.isfinite(values).all():
        raise ValueError(f"expected {count} finite values for {name}")
    return values


def metadata_for(path, exiftool):
    """Read only the fields needed to identify and compare the probe images."""
    command = [
        exiftool, "-j", "-n", "-Model", "-ImageWidth", "-ImageHeight",
        "-Orientation", "-WB_RBLevels", "-ColorMatrix", "-PictureMode",
        "-WhiteBalance2", "-ArtFilter", str(path),
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=True)
    records = json.loads(result.stdout)
    if len(records) != 1:
        raise ValueError("ExifTool did not return one record")
    data = records[0]
    required = ("Model", "ImageWidth", "ImageHeight", "Orientation",
                "PictureMode", "WhiteBalance2", "ArtFilter")
    missing = [key for key in required if key not in data]
    if missing:
        raise ValueError(f"missing EXIF fields: {', '.join(missing)}")
    if (data["Model"], data["ImageWidth"], data["ImageHeight"], data["Orientation"]) != (
        "E-P1", 4032, 2688, 1
    ):
        raise ValueError("JPEG model, dimensions or orientation do not match this probe")
    return {
        "model": data["Model"],
        "size": [data["ImageWidth"], data["ImageHeight"]],
        "picture_mode": data["PictureMode"],
        "white_balance_2": data["WhiteBalance2"],
        "art_filter": data["ArtFilter"],
        "wb_rb_levels": numbers(data, "WB_RBLevels", 4),
        "color_matrix": numbers(data, "ColorMatrix", 9),
    }


def nominal_centers(width, height):
    """Map this probe's raw-grid centers to approximate JPEG positions."""
    return np.array([
        [(50 + (col + 0.5) * 666) * width / 4100,
         (42 + (row + 0.5) * 750) * height / 3084]
        for row in range(4) for col in range(6)
    ])


def measure_windows(jpg, xy):
    """Check that the center and nearby windows remain within uniform patches."""
    median, spread = sample_windows(jpg, xy, 20)
    nearby = []
    for dy in (-100, 0, 100):
        for dx in (-100, 0, 100):
            values, local_spread = sample_windows(jpg, xy + [dx, dy], 20)
            if not np.isfinite(values).all() or not np.isfinite(local_spread).all():
                raise ValueError("a sample window lies outside the image")
            if (local_spread > 4).any():
                raise ValueError("a sample window is not uniform enough for this probe")
            nearby.append(values)
    if (np.ptp(np.stack(nearby), axis=0) > 3).any():
        raise ValueError("nearby windows do not agree on patch values")
    return median, spread


def read_probe(path, kind, exiftool):
    """Read samples and selected EXIF fields from a pinned probe JPEG."""
    sha = check_hash(path, kind)
    metadata = metadata_for(path, exiftool)
    with Image.open(path) as image:
        if image.format != "JPEG" or image.size != tuple(metadata["size"]):
            raise ValueError("JPEG data disagrees with EXIF dimensions")
        jpg = np.asarray(image.convert("RGB"))
    xy = nominal_centers(jpg.shape[1], jpg.shape[0])
    median, spread = measure_windows(jpg, xy)
    return {
        "sha256": sha,
        "metadata": metadata,
        "rgb_median": median.tolist(),
        "spread": spread.tolist(),
        "nominal_centers": xy.tolist(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("natural", type=Path)
    parser.add_argument("pop_art", type=Path)
    parser.add_argument("--exiftool", default="exiftool")
    args = parser.parse_args()
    raw = read_raw(args.raw)
    natural = read_probe(args.natural, "natural", args.exiftool)
    pop_art = read_probe(args.pop_art, "pop_art", args.exiftool)
    if natural["metadata"]["wb_rb_levels"] != pop_art["metadata"]["wb_rb_levels"]:
        raise ValueError("WB levels differ between the two probe images")
    if natural["metadata"]["white_balance_2"] != pop_art["metadata"]["white_balance_2"]:
        raise ValueError("WB settings differ between the two probe images")
    if (str(natural["metadata"]["art_filter"]).split()[0],
        str(pop_art["metadata"]["art_filter"]).split()[0]) != ("0", "2"):
        raise ValueError("EXIF ART filter values do not match the probe settings")
    difference = np.abs(np.asarray(natural["rgb_median"]) - np.asarray(pop_art["rgb_median"]))
    clipping = {}
    for kind, reading in (("natural", natural), ("pop_art", pop_art)):
        rgb = np.asarray(reading["rgb_median"])
        clipping[kind] = int(((rgb <= 1) | (rgb >= 254)).any(axis=1).sum())
    print(json.dumps({
        "raw": raw,
        "natural": natural,
        "pop_art": pop_art,
        "mean_absolute_rgb_difference": float(difference.mean()),
        "patches_differing_by_at_least_5_codes": int((difference.max(axis=1) >= 5).sum()),
        "patches_with_a_channel_at_or_near_endpoint": clipping,
        "sampling": "approximate centers; nearby agreement is not registration validation",
    }, indent=2))


if __name__ == "__main__":
    main()
