"""Photos for the synthetic scan (synthetic.py): its views with small painted images, and the scan as a zip file."""

import json
import sys
import zipfile
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy
import numpy as np
import synthetic

from likeness import pixels
from likeness.constants import SCAN_JSON
from likeness.scan import Scan

# A face for the synthetic scan: target weights the fit should find again.
FACE = {"nose/nose-scale-horiz-incr": 0.6, "chin/chin-width-decr": 0.5, "head/head-oval": 0.5}
# The photos are this fraction of the synthetic scan's 3000 x 4000, to keep the tests light.
SHRINK = 0.1


def painted(scan, cameras, paint):
    """(scan, cameras) with every photo shrunk and painted by paint(view name, x, y) -> (h, w, 3), x and y being
    the pixel centres in the shrunk photo; the intrinsics and cameras are shrunk to match."""
    views, placed = {}, {}
    for name, view in scan.views.items():
        width, height = round(view.width * SHRINK), round(view.height * SHRINK)
        ys, xs = np.mgrid[0:height, 0:width] + 0.5
        scaled = {key: value * SHRINK for key, value in view.intrinsics.items()}
        views[name] = replace(view, image=paint(name, xs, ys), width=width, height=height, intrinsics=scaled)
        placed[name] = replace(cameras[name], fx=cameras[name].fx * SHRINK, fy=cameras[name].fy * SHRINK,
                               cx=cameras[name].cx * SHRINK, cy=cameras[name].cy * SHRINK)
    return Scan(scan.camera, views), placed


def flat(colours):
    """A paint function: one colour everywhere, or per view when colours maps view names to colours."""
    def paint(name, xs, ys):
        colour = colours[name] if isinstance(colours, dict) else colours
        return np.broadcast_to(np.array(colour, np.float32), (*xs.shape, 3)).copy()
    return paint


def write_zip(scan, path):
    """The scan as docs/scan-format.md describes it (JPEG photos)."""
    folder = Path(path).parent
    views = {}
    for name, view in scan.views.items():
        picture = pixels.to_picture(view.image)
        picture.filepath_raw = str(folder / f"{name}.jpg")
        picture.file_format = "JPEG"
        picture.save()
        bpy.data.images.remove(picture)
        views[name] = {"image": f"{name}.jpg", "width": view.width, "height": view.height,
                       "intrinsics": view.intrinsics, "landmarks": view.landmarks.tolist(),
                       "pose": view.pose.tolist(), "yaw_degrees": synthetic.YAWS[name]}
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(SCAN_JSON, json.dumps({"format": 1, "camera": scan.camera, "views": views}))
        for name in views:
            archive.write(folder / f"{name}.jpg", f"{name}.jpg")
