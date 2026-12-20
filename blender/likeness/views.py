"""What one photo gives the texture: how squarely each texel faces the camera, whether anything hides it, and
the photo's colour where the camera sees it."""

import numpy as np

from likeness import camera as cameras
from likeness.constants import DEPTH_CELL, DEPTH_TOLERANCE, FACING_POWER, VIEW_PRIORITY


def origin(camera):
    """The camera's position in the world."""
    return -camera.rotation.T @ camera.translation


def visible(camera, points):
    """Which points the camera sees past the others: a depth buffer of DEPTH_CELL-wide cells keeps the nearest
    point of each, and a point within DEPTH_TOLERANCE of it counts as seen."""
    depth = cameras.to_camera(camera, points)[:, 2]
    pixels = cameras.project(camera, points)
    cell = max(1.0, camera.fx * DEPTH_CELL / depth.mean())
    index = np.floor((pixels - pixels.min(axis=0)) / cell).astype(int)
    columns = index[:, 0].max() + 1
    flat = index[:, 1] * columns + index[:, 0]
    nearest = np.full((index[:, 1].max() + 1) * columns, np.inf)
    np.minimum.at(nearest, flat, depth)
    return depth <= nearest[flat] + DEPTH_TOLERANCE


def weights(view, camera, surface):
    """(T,) each texel's weight in this view: zero where it faces away, is hidden or falls outside the photo."""
    toward = origin(camera) - surface.points
    cosine = (surface.normals * toward).sum(axis=1) / np.linalg.norm(toward, axis=1)
    pixels = cameras.project(camera, surface.points)
    inside = (pixels >= 0).all(axis=1) & (pixels[:, 0] < view.width) & (pixels[:, 1] < view.height)
    squareness = np.maximum(cosine, 0.0) ** FACING_POWER * VIEW_PRIORITY[view.name]
    shown = squareness > 0.0
    squareness[shown] *= inside[shown] & visible(camera, surface.points[shown])
    return squareness


def colours(view, camera, points):
    """(T, 3) the photo's colour at the points' pixels, bilinear (a pixel's centre is at x + 0.5)."""
    pixels = cameras.project(camera, points) - 0.5
    x = np.clip(pixels[:, 0], 0, view.width - 1)
    y = np.clip(pixels[:, 1], 0, view.height - 1)
    x0, y0 = np.minimum(x.astype(int), view.width - 2), np.minimum(y.astype(int), view.height - 2)
    fx, fy = (x - x0)[:, None], (y - y0)[:, None]
    image = view.image
    top = image[y0, x0] * (1 - fx) + image[y0, x0 + 1] * fx
    bottom = image[y0 + 1, x0] * (1 - fx) + image[y0 + 1, x0 + 1] * fx
    return top * (1 - fy) + bottom * fy
