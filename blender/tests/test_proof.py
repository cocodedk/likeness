"""Headless: blender --background --factory-startup --python-exit-code 1 --python blender/tests/test_proof.py"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import photos
import synthetic

import proof
from likeness import judge, mesh, pixels, pose_check, scan
from likeness.constants import (
    JEV_SCRIPT,
    COMPARISON_PNG,
    EXPLODED_DISTANCE,
    JEV_IMAGE_REF,
    JEV_MODEL,
    RENDER_FILL,
    SCORE_JSON,
)

TRUTH = photos.FACE
POSES = {"default", "angry", "smile", "afraid"}
SKIN = (0.2, 0.7, 0.3)
COLOUR_TOLERANCE = 0.05
# Of the head's picture, at least this share must be head (not backdrop) and the head must be skin-coloured.
HEAD_SHARE = 0.05
CANNED_SCORE = 0.83
NAME = "synthetic"


def test_the_fitted_head_takes_the_default_pose_and_three_expressions():
    body = mesh.default_human()
    synthetic.shape(body, TRUTH)
    moves = pose_check.check(body)
    assert set(moves) == POSES, moves
    assert all(np.isfinite(list(moves.values()))) and max(moves.values()) < EXPLODED_DISTANCE, moves


def test_an_exploded_head_is_caught():
    body = mesh.default_human()
    synthetic.shape(body, TRUTH)
    pose_check.EXPLODED_DISTANCE = 1e-6  # so any expression counts as exploded
    try:
        pose_check.check(body)
    except ValueError as error:
        assert "moved" in str(error), error
        return
    finally:
        pose_check.EXPLODED_DISTANCE = EXPLODED_DISTANCE
    raise AssertionError("an expression moved the head and the check did not notice")


def test_the_proof_renders_scores_and_poses_a_synthetic_scan():
    body = mesh.default_human()
    made, cameras = synthetic.make_scan(body, TRUTH)
    shrunk, _ = photos.painted(made, cameras, photos.flat(SKIN))
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / f"{NAME}.zip"
        photos.write_zip(shrunk, path)
        asked = []
        assert proof.prove(path, Path(folder) / "proof", ask=lambda png: asked.append(png) or CANNED_SCORE)
        out = Path(folder) / "proof" / NAME
        picture = scan.read_image(out / COMPARISON_PNG.format(name=NAME))
        record = json.loads((out / SCORE_JSON.format(name=NAME)).read_text())
    assert asked == [out / COMPARISON_PNG.format(name=NAME)]
    assert record["score"] == CANNED_SCORE and record["passed"] and set(record["moves"]) == POSES, record
    height, width = picture.shape[:2]
    head, photo = picture[:, :width // 2], picture[:, width // 2:]
    assert np.abs(photo - SKIN).max() < COLOUR_TOLERANCE, "the photo is not on the right"
    backdrop = (np.abs(head - RENDER_FILL).max(axis=2) < COLOUR_TOLERANCE).mean()
    skin = (np.abs(head - SKIN).max(axis=2) < COLOUR_TOLERANCE).mean()
    assert 1 - backdrop > HEAD_SHARE and skin > HEAD_SHARE, (backdrop, skin, height, width)


def test_jev_accepts_the_question_and_the_picture():
    if not JEV_SCRIPT.exists():  # the jev-decisions client is not bundled (README, Proof)
        print(f"skipped: no Jev client at {JEV_SCRIPT}")
        return
    with tempfile.TemporaryDirectory() as folder:
        request, image = Path(folder) / "request.json", Path(folder) / "picture.png"
        request.write_text(json.dumps(judge.request()))
        pixels.write_png(image, np.full((400, 600, 3), 0.5, np.float32))
        done = subprocess.run(judge.command(request, image) + ["--dry-run"], capture_output=True, text=True,
                              check=False)
    assert done.returncode == 0, done.stdout + done.stderr
    sent = json.loads(done.stdout)
    assert sent["model"] == JEV_MODEL and sent["assets"][JEV_IMAGE_REF]["format"] == "png", sent


def test_the_score_is_read_from_jevs_report():
    report = {"decisions": {"match": {"value": True, "probability": CANNED_SCORE, "status": "selected"}}}
    assert judge.score(json.dumps(report)) == CANNED_SCORE


def main():
    tests = [test for name, test in sorted(globals().items()) if name.startswith("test_")]
    for test in tests:
        test()
        print(f"passed {test.__name__}")
    print(f"{len(tests)} tests passed")


main()
