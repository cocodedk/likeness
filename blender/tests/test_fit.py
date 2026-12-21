"""Headless: blender --background --factory-startup --python-exit-code 1 --python blender/tests/test_fit.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import synthetic
from likeness import camera, fit, mesh, targets
from likeness.constants import FACE_MESH_LANDMARKS, LANDMARK_MAP_PATH

# The face the synthetic scan is made from: pairs on both sides of zero and a one-way target.
TRUTH = {"nose/nose-scale-horiz-incr": 0.6, "chin/chin-width-decr": 0.5, "mouth/mouth-scale-horiz-incr": 0.4,
         "head/head-oval": 0.5, "eyes/l-eye-scale-decr": 0.3, "eyes/r-eye-scale-decr": 0.3}
WEIGHT_TOLERANCE = 0.1
# Every other weight stays this small.
STRAY_TOLERANCE = 0.1
PIXEL_TOLERANCE = 1.0
# The fitted head, on a 3000 x 4000 photo, may miss a landmark by this many pixels (the ridge pulls a little).
FIT_PIXEL_TOLERANCE = 10.0
CAMERA_NUDGE = np.array([0.05, -0.03, 0.04])
TRANSLATION_NUDGE = np.array([0.01, -0.02, 0.03])
MIN_MAPPED = 450


def test_landmark_map_covers_the_face():
    marks, verts = fit.landmark_map()
    body = mesh.default_human()
    assert len(marks) >= MIN_MAPPED and marks.max() < FACE_MESH_LANDMARKS, (len(marks), LANDMARK_MAP_PATH)
    skin = {i for face in mesh.body_faces(body) for i in face}
    assert set(verts) <= skin


def test_targets_pair_opposites():
    body = mesh.default_human()
    face = targets.load(body, fit.landmark_map()[1])
    assert "nose/nose-scale-horiz-decr" == face.negative[face.positive.index("nose/nose-scale-horiz-incr")]
    assert face.negative[face.positive.index("head/head-oval")] is None
    assert not any(name.startswith("head/head-trans-") for name in face.positive)


def test_camera_refine_recovers_a_nudged_camera():
    body = mesh.default_human()
    points = mesh.vertices(body)[fit.landmark_map()[1]]
    centre = points.mean(axis=0)
    true = synthetic.place(centre, synthetic.YAWS["left"])
    seen = fit.project(true, points)
    nudged = camera.Camera(camera.rotation_from(CAMERA_NUDGE) @ true.rotation, true.translation + TRANSLATION_NUDGE,
                           true.fx, true.fy, true.cx, true.cy)
    found = camera.refine(nudged, points, seen)
    assert np.abs(fit.project(found, points) - seen).max() < PIXEL_TOLERANCE


def test_fit_recovers_known_weights():
    body = mesh.default_human()
    scan, _ = synthetic.make_scan(body, TRUTH)
    result = fit.fit(scan, body)
    for name, weight in TRUTH.items():
        assert abs(result.weights.get(name, 0.0) - weight) < WEIGHT_TOLERANCE, (name, weight, result.weights)
    strays = {n: w for n, w in result.weights.items() if n not in TRUTH and w > STRAY_TOLERANCE}
    assert not strays, strays
    marks, verts = fit.landmark_map()
    synthetic.shape(body, result.weights)
    points = mesh.vertices(body)[verts]
    for name, view in scan.views.items():
        seen = view.landmarks[marks, :2] * (view.width, view.height)
        miss = np.abs(fit.project(result.cameras[name], points) - seen).max()
        assert miss < FIT_PIXEL_TOLERANCE, (name, miss)


def main():
    tests = [test for name, test in sorted(globals().items()) if name.startswith("test_")]
    for test in tests:
        test()
        print(f"passed {test.__name__}")
    print(f"{len(tests)} tests passed")


main()
