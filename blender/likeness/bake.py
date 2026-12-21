"""Bake the scan's photos onto the fitted head's UV texture.

Each photo is projected through its fitted camera onto the head's texels, weighted by how squarely the surface
faces that camera (the front photo first, then the profiles) and by whether anything hides it, each photo brought to
the same exposure first. The weighted
colours are feathered so the seams between photos blend, and what no photo saw squarely fades to the skin colour:
the median of the photos' colour on the cheeks.
"""

import numpy as np

from likeness import fit, mesh, pixels, texels, views
from likeness.constants import (
    CHEEK_LANDMARKS,
    CHEEK_RADIUS,
    CHIN_LANDMARK,
    FEATHER_PASSES,
    FEATHER_TEXELS,
    FULL_COVERAGE,
    NO_WEIGHT,
    RGB,
    TEXTURE_SIZE,
)


def box_blur(layer, axis):
    """The mean over 2 * FEATHER_TEXELS + 1 texels along an axis, zero beyond the map's edge."""
    spaced = [(0, 0)] * layer.ndim
    spaced[axis] = (FEATHER_TEXELS, FEATHER_TEXELS)
    padded = np.pad(layer, spaced)
    taps = [padded[(slice(None),) * axis + (slice(k, k + layer.shape[axis]),)] for k in range(2 * FEATHER_TEXELS + 1)]
    return sum(taps) / len(taps)


def feather(layer):
    for _ in range(FEATHER_PASSES):
        for axis in (0, 1):
            layer = box_blur(layer, axis)
    return layer


def skin_colour(head_obj, surface, photo, coverage):
    """The median photo colour on the cheeks' texels that the photos see squarely."""
    marks, verts = fit.landmark_map()
    where = dict(zip(marks.tolist(), verts.tolist()))
    cheeks = mesh.vertices(head_obj)[[where[m] for m in CHEEK_LANDMARKS]]
    near = np.zeros(len(surface.flat), bool)
    for cheek in cheeks:
        near |= np.linalg.norm(surface.points - cheek, axis=1) < CHEEK_RADIUS
    near &= coverage.reshape(-1)[surface.flat] >= 1.0
    if not near.any():
        raise ValueError("no photo sees the cheeks squarely: cannot tell the skin colour")
    return np.median(photo.reshape(-1, RGB)[surface.flat[near]], axis=0)


def bake(scan, head_obj, fit_result, out_png_path):
    """Write the head's texture, TEXTURE_SIZE square, to out_png_path. head_obj must already wear
    fit_result.weights as shape keys: the head is baked as it is."""
    surface = texels.surface(head_obj, TEXTURE_SIZE)
    total = np.zeros((TEXTURE_SIZE, TEXTURE_SIZE, RGB + 1), np.float32)
    gains = views.gains(scan)
    marks, verts = fit.landmark_map()
    chin = mesh.vertices(head_obj)[verts[list(marks).index(CHIN_LANDMARK)], 2]
    above = surface.points[:, 2] >= chin
    for name, view in scan.views.items():
        camera = fit_result.cameras[name]
        weight = views.weights(view, camera, surface) * above
        layer = np.zeros((TEXTURE_SIZE * TEXTURE_SIZE, RGB + 1), np.float32)
        layer[surface.flat, :RGB] = views.colours(view, camera, surface.points) * gains[name] * weight[:, None]
        layer[surface.flat, RGB] = weight
        total += feather(layer.reshape(TEXTURE_SIZE, TEXTURE_SIZE, RGB + 1))
    photo = total[:, :, :RGB] / np.maximum(total[:, :, RGB:], NO_WEIGHT)
    coverage = np.minimum(total[:, :, RGB] / FULL_COVERAGE, 1.0)
    skin = skin_colour(head_obj, surface, photo, coverage)
    pixels.write_png(out_png_path, photo * coverage[:, :, None] + skin * (1.0 - coverage[:, :, None]))
