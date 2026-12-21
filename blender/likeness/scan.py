"""Read a scan file (docs/scan-format.md): the photos, landmarks, poses and intrinsics per view."""

import json
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path

import bpy
import numpy as np

from likeness.constants import (
    LANDMARK_COUNT,
    POSE_SIZE,
    RGB,
    SCAN_FORMAT,
    SCAN_JSON,
    XYZ,
)

CHANNELS = 4


@dataclass
class View:
    name: str
    image: np.ndarray  # (height, width, 3) float, row 0 at the top
    width: int
    height: int
    intrinsics: dict  # fx, fy, cx, cy in pixels
    landmarks: np.ndarray  # (478, 3), x and y normalised to the image
    pose: np.ndarray  # (4, 4), MediaPipe's facial transformation matrix


@dataclass
class Scan:
    camera: str
    views: dict  # view name -> View


def read_image(path):
    """An image file as (height, width, 3) floats, top row first."""
    image = bpy.data.images.load(str(path))
    width, height = image.size
    flat = np.empty(width * height * CHANNELS, np.float32)
    image.pixels.foreach_get(flat)
    bpy.data.images.remove(image)
    return flat.reshape(height, width, CHANNELS)[::-1, :, :RGB].copy()


def read_view(folder, name, entry):
    landmarks = np.array(entry["landmarks"], float)
    pose = np.array(entry["pose"], float)
    if landmarks.shape != (LANDMARK_COUNT, XYZ) or pose.shape != (POSE_SIZE, POSE_SIZE):
        raise ValueError(f"view {name}: landmarks {landmarks.shape}, pose {pose.shape}")
    picture = (folder / entry["image"]).resolve()
    if not picture.is_relative_to(folder.resolve()):
        raise ValueError(f"view {name}: its picture {entry['image']!r} lies outside the scan")
    image = read_image(picture)
    if image.shape[:2] != (entry["height"], entry["width"]):
        raise ValueError(f"view {name}: image is {image.shape[:2]}, scan.json says "
                         f"{(entry['height'], entry['width'])}")
    return View(name, image, entry["width"], entry["height"], dict(entry["intrinsics"]), landmarks, pose)


def load(path):
    with tempfile.TemporaryDirectory() as folder, zipfile.ZipFile(path) as archive:
        archive.extractall(folder)
        info = json.loads((Path(folder) / SCAN_JSON).read_text())
        if info["format"] != SCAN_FORMAT:
            raise ValueError(f"scan format {info['format']}, this reads {SCAN_FORMAT}")
        views = {name: read_view(Path(folder), name, entry) for name, entry in info["views"].items()}
    return Scan(info["camera"], views)
