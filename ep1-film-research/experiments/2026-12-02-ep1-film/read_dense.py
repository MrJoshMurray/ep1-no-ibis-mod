"""Read the recorded E-P1 dense-grid JPEG and flag uncertain patch samples."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "2026-11-09-film-portra"))
from patch_sampling import sample_windows
from read_probe import metadata_for

JPEG_HASH = "12b91858e6b829d89b749cf937dd4aea5f592d8d3917b6745ace91b830aae05b"
LAYOUT_HASH = "6809b280e756b77dc1bc5a19d413e48a05c0e23577f506c373254335bcdb1c77"


def require_hash(path, expected):
    """Reject an input other than the recorded JPEG or layout."""
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != expected:
        raise ValueError(f"{path.name}: unexpected SHA-256")
    return digest


def measure_grid(jpg, xy):
    """Sample nine nearby windows and flag nonuniform or ambiguous samples."""
    values, spreads = [], []
    for dy in (-4, 0, 4):
        for dx in (-4, 0, 4):
            median, spread = sample_windows(jpg, xy + [dx, dy], 4)
            values.append(median)
            spreads.append(spread)
    values, spreads = np.stack(values), np.stack(spreads)
    if not np.isfinite(values).all() or not np.isfinite(spreads).all():
        raise ValueError("one or more sample windows fall outside the JPEG")
    disagreement = np.ptp(values, axis=0).max(axis=1)
    maximum_spread = spreads.max(axis=0)
    good = (disagreement <= 3) & (maximum_spread <= 4)
    return values[4], maximum_spread, disagreement, good


def verify_repeats(rgb, kind, measured, good):
    """Check that the five spatially separated cube repeats agree."""
    cube = kind == 2
    unique, inverse, counts = np.unique(rgb[cube], axis=0, return_inverse=True, return_counts=True)
    if len(unique) != 343 or not np.all(counts == 5):
        raise ValueError("unexpected repeated color cube")
    values, valid = measured[cube], good[cube]
    largest = 0.0
    for i in range(len(unique)):
        samples = values[(inverse == i) & valid]
        if len(samples) < 2:
            raise ValueError("too few valid measurements for a repeated color")
        largest = max(largest, float(np.abs(samples - np.median(samples, axis=0)).max()))
    if largest > 3:
        raise ValueError("repeated color samples do not agree")
    return largest


def read(jpeg, layout, exiftool):
    """Read the recorded JPEG without applying a camera color model."""
    require_hash(jpeg, JPEG_HASH)
    require_hash(layout, LAYOUT_HASH)
    metadata = metadata_for(jpeg, exiftool)
    if str(metadata["art_filter"]).split()[0] != "0":
        raise ValueError("expected an ART-off JPEG")
    with Image.open(jpeg) as image:
        if image.format != "JPEG" or image.size != tuple(metadata["size"]):
            raise ValueError("JPEG data disagrees with EXIF dimensions")
        jpg = np.asarray(image.convert("RGB"))
    with np.load(layout, allow_pickle=False) as data:
        pos = data["pos"].copy()
        rgb = data["raw_rgb"].copy()
        kind = data["kind"].copy()
        markers = data["markers"].copy()
        width, height = int(data["width"]), int(data["height"])
        patch, x0, y0 = int(data["patch"]), int(data["x0"]), int(data["y0"])
    crop_x, crop_y = (width - jpg.shape[1]) // 2, (height - jpg.shape[0]) // 2
    cells = np.concatenate((pos, markers))
    xy = np.column_stack((x0 + cells[:, 1] * patch + patch // 2 - crop_x,
                          y0 + cells[:, 0] * patch + patch // 2 - crop_y))
    measured, spread, disagreement, good = measure_grid(jpg, xy)
    n = len(pos)
    marker_values, marker_good = measured[n:], good[n:]
    if not marker_good.all() or np.ptp(marker_values, axis=0).max() > 3:
        raise ValueError("registration marker samples do not agree")
    repeat_error = verify_repeats(rgb, kind, measured[:n], good[:n])
    return {
        "pos": pos, "raw_rgb": rgb, "kind": kind, "xy": xy[:n],
        "jpg": measured[:n], "spread": spread[:n],
        "disagreement": disagreement[:n], "good": good[:n],
    }, metadata, repeat_error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jpeg", type=Path)
    parser.add_argument("layout", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--exiftool", default="exiftool")
    args = parser.parse_args()
    samples, metadata, repeat_error = read(args.jpeg, args.layout, args.exiftool)
    with args.output.open("xb") as stream:
        np.savez(stream, **samples)
    good, jpg = samples["good"], samples["jpg"]
    endpoint = ((jpg <= 1) | (jpg >= 254)).any(axis=1)
    print(json.dumps({
        "metadata": metadata,
        "patches": len(good),
        "usable_patches": int(good.sum()),
        "rejected_patches": int((~good).sum()),
        "endpoint_patches": int((endpoint & good).sum()),
        "held_out_usable": int(((samples["kind"] == 4) & good).sum()),
        "repeat_max_deviation": repeat_error,
        "sampling": "approximate centered crop, checked against nearby windows and repeats",
    }, indent=2))


if __name__ == "__main__":
    main()
