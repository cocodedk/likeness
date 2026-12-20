"""Fit MPFB's face targets to a scan's landmarks: a camera per view and one shared set of weights, in turns.

Each round (a) places every view's camera against the head as it now is (camera.refine), then (b) solves the
weights by bounded linear least squares on the landmarks, linearised at the current head, with a small ridge. The
temples' landmarks weigh more: they are all that tells how wide the skull above them is.
"""

import json
from dataclasses import dataclass

import numpy as np

from likeness import camera as cameras
from likeness import mesh, targets
from likeness.camera import (
    project,  # also fit.project(camera, verts), part of the interface
)
from likeness.constants import (
    CRANIUM_LANDMARKS,
    CRANIUM_STRESS,
    FACING,
    FIT_ROUNDS,
    LANDMARK_MAP_PATH,
    REGULARISER,
    WEIGHT_CUTOFF,
    WEIGHT_LIMIT,
    WEIGHT_SWEEPS,
)


@dataclass
class Fit:
    weights: dict  # target name -> weight, the DETAILS shape
    cameras: dict  # view name -> camera.Camera


def landmark_map():
    """(landmark indices, their base-mesh vertex indices) from landmark_map.json."""
    pairs = sorted((int(k), v) for k, v in json.loads(LANDMARK_MAP_PATH.read_text()).items())
    marks, verts = zip(*pairs)
    return np.array(marks), np.array(verts)


def box_ridge(matrix, target, lowest, highest, regulariser, sweeps):
    """min |matrix w - target|^2 + regulariser |w|^2 with lowest <= w <= highest, by coordinate descent."""
    hessian = matrix.T @ matrix + regulariser * np.eye(matrix.shape[1])
    gradient = matrix.T @ target
    weights = np.zeros(matrix.shape[1])
    for _ in range(sweeps):
        for k in range(len(weights)):
            free = gradient[k] - hessian[k] @ weights + hessian[k, k] * weights[k]
            weights[k] = np.clip(free / hessian[k, k], lowest[k], highest[k])
    return weights


def facing(camera, points, normals):
    """Which points turn toward the camera."""
    seen = cameras.to_camera(camera, points)
    turned = normals @ camera.rotation.T
    return (turned * -seen).sum(axis=1) / np.linalg.norm(seen, axis=1) > FACING


def weight_rows(camera, points, deltas, seen, weights, shown, stress):
    """One view's linearised equations for the weights, in normalised image units, each landmark's scaled by the
    square root of its stress: (rows, right-hand side)."""
    jacobian = cameras.projection_jacobian(camera, cameras.to_camera(camera, points))[shown]
    moved = np.einsum("nij,jl,knl->nik", jacobian, camera.rotation, deltas[:, shown])
    scale = np.repeat(np.sqrt(stress[shown]), 2)[:, None] / camera.fx
    rows = moved.reshape(-1, len(weights)) * scale
    residual = (seen - project(camera, points))[shown].reshape(-1) * scale[:, 0]
    return rows, residual + rows @ weights


def fit(scan, head_obj):
    marks, verts = landmark_map()
    base = mesh.vertices(head_obj)[verts]
    normals = mesh.normals(head_obj)[verts]
    face = targets.load(head_obj, verts)
    seen = {name: view.landmarks[marks, :2] * (view.width, view.height) for name, view in scan.views.items()}
    weights = np.zeros(len(face.positive))
    placed = {name: cameras.start(view, base, seen[name]) for name, view in scan.views.items()}
    highest = np.full(len(weights), WEIGHT_LIMIT)
    stress = np.where(np.isin(marks, CRANIUM_LANDMARKS), CRANIUM_STRESS, 1.0)
    for _ in range(FIT_ROUNDS):
        deltas = face.deltas(weights)
        points = base + np.einsum("k,kmx->mx", weights, deltas)
        rows, right = [], []
        for name in scan.views:
            shown = facing(placed[name], points, normals)
            placed[name] = cameras.refine(placed[name], points[shown], seen[name][shown])
            view_rows, view_right = weight_rows(placed[name], points, deltas, seen[name], weights, shown,
                                                   stress)
            rows.append(view_rows)
            right.append(view_right)
        weights = box_ridge(np.vstack(rows), np.concatenate(right), face.lowest, highest, REGULARISER,
                            WEIGHT_SWEEPS)
    named = {k: w for k, w in face.named(weights).items() if w > WEIGHT_CUTOFF}
    return Fit(named, placed)
