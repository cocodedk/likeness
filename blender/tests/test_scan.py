"""Headless: blender --background --factory-startup --python-exit-code 1 --python blender/tests/test_scan.py"""

import json
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import bpy
import numpy as np
from likeness import scan
from likeness.constants import LANDMARK_COUNT, POSE_SIZE, SCAN_JSON, XYZ

WIDTH, HEIGHT = 64, 48
# The photo: red on top, blue below, so a flipped image shows.
TOP, BOTTOM = (1.0, 0.0, 0.0, 1.0), (0.0, 0.0, 1.0, 1.0)
COLOUR_TOLERANCE = 0.1
INTRINSICS = {"fx": 50.0, "fy": 50.0, "cx": 32.0, "cy": 24.0}


def photo(path):
    image = bpy.data.images.new("photo", WIDTH, HEIGHT)
    rows = [BOTTOM] * (HEIGHT // 2) + [TOP] * (HEIGHT - HEIGHT // 2)  # Blender's row 0 is the bottom
    image.pixels.foreach_set(np.repeat(np.array(rows, np.float32), WIDTH, axis=0).ravel())
    image.filepath_raw = str(path)
    image.file_format = "JPEG"
    image.save()
    bpy.data.images.remove(image)


def write_scan(folder, scan_format=1):
    photo(folder / "front.jpg")
    landmarks = np.linspace(0, 1, LANDMARK_COUNT * XYZ).reshape(LANDMARK_COUNT, XYZ)
    view = {"image": "front.jpg", "width": WIDTH, "height": HEIGHT, "intrinsics": INTRINSICS,
            "landmarks": landmarks.tolist(), "pose": np.eye(POSE_SIZE).tolist(), "yaw_degrees": 0.0}
    info = {"format": scan_format, "camera": "back", "views": {"front": view}}
    path = folder / "scan.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(SCAN_JSON, json.dumps(info))
        archive.write(folder / "front.jpg", "front.jpg")
    return path, landmarks


def test_load_reads_every_field():
    with tempfile.TemporaryDirectory() as folder:
        path, landmarks = write_scan(Path(folder))
        loaded = scan.load(path)
    view = loaded.views["front"]
    assert loaded.camera == "back" and view.name == "front"
    assert (view.width, view.height, view.intrinsics) == (WIDTH, HEIGHT, INTRINSICS)
    assert np.allclose(view.landmarks, landmarks) and np.allclose(view.pose, np.eye(POSE_SIZE))
    assert view.image.shape == (HEIGHT, WIDTH, XYZ)
    assert np.abs(view.image[0, 0] - TOP[:XYZ]).max() < COLOUR_TOLERANCE
    assert np.abs(view.image[-1, 0] - BOTTOM[:XYZ]).max() < COLOUR_TOLERANCE


def test_load_refuses_another_format():
    with tempfile.TemporaryDirectory() as folder:
        path, _ = write_scan(Path(folder), scan_format=2)
        try:
            scan.load(path)
        except ValueError:
            return
    raise AssertionError("a format 2 scan was read")


def main():
    tests = [test for name, test in sorted(globals().items()) if name.startswith("test_")]
    for test in tests:
        test()
        print(f"passed {test.__name__}")
    print(f"{len(tests)} tests passed")


main()
