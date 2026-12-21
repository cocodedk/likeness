"""A synthetic scan: the default human with known targets, seen by known phone cameras, no photos."""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np

from likeness import build, camera, fit, mesh
from likeness.constants import (
    BLENDER_TO_CANONICAL,
    FACE_BELOW_CROWN,
    LANDMARK_COUNT,
    OPENGL_TO_OPENCV,
    POSE_SIZE,
    XYZ,
)
from likeness.scan import Scan, View

# A phone photo (docs/scan-format.md): 3000 x 4000, 65 degree vertical field of view, at arm's length.
WIDTH, HEIGHT = 3000, 4000
FIELD_OF_VIEW_DEGREES = 65
FOCAL = HEIGHT / 2 / math.tan(math.radians(FIELD_OF_VIEW_DEGREES / 2))
DISTANCE = 0.5
YAWS = {"front": 0.0, "left": 45.0, "right": -45.0}
# How wrong MediaPipe's pose may be, degrees about each axis.
POSE_ERROR = (4.0, -3.0, 2.0)


def place(centre, yaw_degrees):
    """The camera at DISTANCE from the face's middle, turned toward its left cheek by yaw."""
    yaw = math.radians(yaw_degrees)
    origin = centre + DISTANCE * np.array([math.sin(yaw), -math.cos(yaw), 0.0])
    forward = (centre - origin) / np.linalg.norm(centre - origin)
    down = np.array([0.0, 0.0, -1.0]) - forward * -forward[2]
    down /= np.linalg.norm(down)
    rotation = np.array([np.cross(down, forward), down, forward])
    return camera.Camera(rotation, -rotation @ origin, FOCAL, FOCAL, WIDTH / 2, HEIGHT / 2)


def pose_of(placed):
    """What MediaPipe would report for this camera, a few degrees off."""
    error = camera.rotation_from(np.radians(POSE_ERROR))
    rotation = np.diag(OPENGL_TO_OPENCV) @ error @ placed.rotation @ np.array(BLENDER_TO_CANONICAL).T
    pose = np.eye(POSE_SIZE)
    pose[:XYZ, :XYZ] = rotation
    return pose


shape = build.shape  # load the targets onto the body as the product does; returns their shape keys


def make_scan(body, weights):
    """The scan of the body shaped by weights; the targets are taken off again afterwards. Returns (scan,
    cameras)."""
    keys = shape(body, weights)
    marks, verts = fit.landmark_map()
    points = mesh.vertices(body)
    centre = np.array([0.0, 0.0, points[:, 2].max() - FACE_BELOW_CROWN])
    views, cameras = {}, {}
    for name, yaw in YAWS.items():
        cameras[name] = place(centre, yaw)
        landmarks = np.zeros((LANDMARK_COUNT, XYZ))
        landmarks[marks, :2] = fit.project(cameras[name], points[verts]) / (WIDTH, HEIGHT)
        intrinsics = {"fx": FOCAL, "fy": FOCAL, "cx": WIDTH / 2, "cy": HEIGHT / 2}
        image = np.zeros((1, 1, XYZ))
        views[name] = View(name, image, WIDTH, HEIGHT, intrinsics, landmarks, pose_of(cameras[name]))
    for key in keys:
        key.value = 0.0
    return Scan("back", views), cameras
