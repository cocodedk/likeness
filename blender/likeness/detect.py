"""Run MediaPipe Face Landmarker on images; prints {image path: [[x, y, z], ...] or null} as JSON.

Runs in the repo's .venv (mediapipe does not live in Blender's Python):
    ../.venv/bin/python -m likeness.detect IMAGE...    (from blender/)
Fetches the model into models/ on first use.
"""

import json
import sys
import urllib.request

import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

from likeness.constants import MODEL_PATH, MODEL_URL


def landmarker():
    if not MODEL_PATH.exists():
        MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
        partial = MODEL_PATH.with_name(MODEL_PATH.name + ".part")  # a broken download never passes for the model
        urllib.request.urlretrieve(MODEL_URL, partial)
        partial.replace(MODEL_PATH)
    options = vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=str(MODEL_PATH)))
    return vision.FaceLandmarker.create_from_options(options)


def main(paths):
    found = {}
    with landmarker() as marker:
        for path in paths:
            faces = marker.detect(mp.Image.create_from_file(path)).face_landmarks
            found[path] = [[p.x, p.y, p.z] for p in faces[0]] if faces else None
    print(json.dumps(found))


if __name__ == "__main__":
    main(sys.argv[1:])
