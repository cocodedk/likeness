"""Headless: blender --background --factory-startup --python-exit-code 1 --python blender/tests/test_bake.py"""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import photos
import synthetic

from likeness import bake, camera, fit, mesh, scan, texels, views
from likeness.constants import TEXTURE_SIZE
from likeness.scan import Scan

TRUTH = photos.FACE
SKIN = (0.8, 0.6, 0.5)
FRONT, LEFT, RIGHT = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
COLOUR_TOLERANCE = 0.02
# A texel counts as facing a direction when its normal is this close to it (cosine); it must lie in the face's band.
SQUARE = 0.95
FACE_BAND = (1.50, 1.56)
FACE_FRONT = -0.1  # y of the face's plane, metres: the face is the texels in front of it
# The few texels on a UV seam may borrow a neighbour's colour; the rest of the face must be right.
SEAM_PERCENTILE = 95
NOSE_TIP = 4  # MediaPipe's landmark
# How far a vertex's own texel may be from the vertex (metres).
TEXEL_REACH = 0.002
# How many texels each check looks at.
SAMPLE_TEXELS = 300


def dressed(paint, weights=TRUTH):
    """(body, scan with painted photos, fit result) for the synthetic face."""
    body = mesh.default_human()
    made, cameras = synthetic.make_scan(body, weights)
    synthetic.shape(body, weights)
    shrunk, placed = photos.painted(made, cameras, paint)
    return body, shrunk, fit.Fit(weights, placed)


def baked(body, shrunk, result, folder):
    path = Path(folder) / "face.png"
    bake.bake(shrunk, body, result, path)
    return scan.read_image(path)


def facing_texels(surface, direction):
    """Indices (into the surface's texels) of texels in the face's band whose normal faces direction."""
    band = (surface.points[:, 2] > FACE_BAND[0]) & (surface.points[:, 2] < FACE_BAND[1])
    found = np.flatnonzero(band & (surface.normals @ np.array(direction) > SQUARE))
    return found[::max(1, len(found) // SAMPLE_TEXELS)]


def texel_colours(image, surface, chosen):
    return image.reshape(-1, 3)[surface.flat[chosen]]


def test_flat_photos_bake_a_flat_texture():
    body, shrunk, result = dressed(photos.flat(SKIN))
    with tempfile.TemporaryDirectory() as folder:
        image = baked(body, shrunk, result, folder)
    assert image.shape == (TEXTURE_SIZE, TEXTURE_SIZE, 3)
    assert np.abs(image - SKIN).max() < COLOUR_TOLERANCE, np.abs(image - SKIN).max()


def test_each_photo_paints_what_it_faces():
    colours = {"front": FRONT, "left": LEFT, "right": RIGHT}
    body, shrunk, result = dressed(photos.flat(colours))
    surface = texels.surface(body, TEXTURE_SIZE)
    with tempfile.TemporaryDirectory() as folder:
        image = baked(body, shrunk, result, folder)
    for direction, colour in (((0, -1, 0), FRONT), ((1, 0, 0), LEFT), ((-1, 0, 0), RIGHT)):
        chosen = facing_texels(surface, direction)
        assert len(chosen) >= SAMPLE_TEXELS, (direction, len(chosen))
        found = np.median(texel_colours(image, surface, chosen), axis=0)
        assert found.argmax() == np.argmax(colour) and found.max() > 0.5, (direction, found)
        if direction != (0, -1, 0):  # only one photo sees a side of the head squarely
            assert np.abs(found - colour).max() < COLOUR_TOLERANCE, (direction, found)


def test_photo_lands_where_the_camera_projects_it():
    """A photo that is a colour ramp in x and y comes out on the texels at the ramp's value for their pixel."""
    ramp = lambda name, xs, ys: np.stack([xs / (xs.max() + 0.5), ys / (ys.max() + 0.5), np.full(xs.shape, 0.5)], axis=-1)
    body, shrunk, result = dressed(ramp)
    only_front = Scan(shrunk.camera, {"front": shrunk.views["front"]})
    view = only_front.views["front"]
    surface = texels.surface(body, TEXTURE_SIZE)
    with tempfile.TemporaryDirectory() as folder:
        image = baked(body, only_front, result, folder)
    chosen = facing_texels(surface, (0, -1, 0))
    chosen = chosen[surface.points[chosen, 1] < FACE_FRONT]  # the face itself: nothing hides it from the front
    pixels = fit.project(result.cameras["front"], surface.points[chosen])
    expected = np.column_stack([pixels[:, 0] / view.width, pixels[:, 1] / view.height])
    found = texel_colours(image, surface, chosen)[:, :2]
    miss = np.abs(found - expected).max(axis=1)
    assert np.percentile(miss, SEAM_PERCENTILE) < COLOUR_TOLERANCE, np.percentile(miss, [50, SEAM_PERCENTILE, 100])


def test_texels_hold_the_vertices_they_are_drawn_from():
    body = mesh.default_human()
    surface = texels.surface(body, TEXTURE_SIZE)
    marks, verts = fit.landmark_map()
    nose = verts[list(marks).index(NOSE_TIP)]
    loop = next(i for i, loop in enumerate(body.data.loops) if loop.vertex_index == nose)
    u, v = body.data.uv_layers.active.data[loop].uv
    flat = int((1 - v) * TEXTURE_SIZE) * TEXTURE_SIZE + int(u * TEXTURE_SIZE)
    row = np.searchsorted(surface.flat, flat)
    assert surface.flat[row] == flat
    assert np.linalg.norm(surface.points[row] - mesh.vertices(body)[nose]) < TEXEL_REACH
    assert np.allclose(np.linalg.norm(surface.normals, axis=1), 1.0)


def test_a_point_behind_another_is_hidden():
    looking = camera.Camera(np.eye(3), np.zeros(3), 100.0, 100.0, 0.0, 0.0)
    points = np.array([[0.0, 0.0, 1.0], [0.0, 0.0, 2.0], [0.5, 0.0, 2.0]])
    assert views.visible(looking, points).tolist() == [True, False, True]


def test_no_photo_means_no_skin_colour():
    body = mesh.default_human()
    try:
        with tempfile.TemporaryDirectory() as folder:
            bake.bake(Scan("back", {}), body, fit.Fit({}, {}), Path(folder) / "face.png")
    except ValueError:
        return
    raise AssertionError("a texture was baked from no photos")


def main():
    tests = [test for name, test in sorted(globals().items()) if name.startswith("test_")]
    for test in tests:
        test()
        print(f"passed {test.__name__}")
    print(f"{len(tests)} tests passed")


main()
