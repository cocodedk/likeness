"""One-time script: which MPFB base-mesh vertex each MediaPipe face landmark sits on.

Renders the default human's face from the front and both sides and runs MediaPipe Face Landmarker on the renders.
Each landmark's ray, cast in each view onto the skin, gives one candidate vertex (the hit polygon's nearest
corner); the landmark keeps the candidate that lands nearest to it across the views (median), and is left out
if even that misses by more than MAP_TOLERANCE (the closed mouth's inner lip, outline points that slide with the
view). Writes landmark_map.json.

    blender --background --factory-startup --python blender/likeness/landmark_map.py
"""

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from likeness import map_render, mesh
from likeness.constants import (
    FACE_MESH_LANDMARKS,
    LANDMARK_MAP_PATH,
    MAP_TOLERANCE,
)


def cast(tree, faces, points, origin, directions):
    """Per ray, the nearest corner of the skin polygon it hits, or None."""
    found = []
    for direction in directions:
        hit, _, polygon, _ = tree.ray_cast(Vector(origin), Vector(direction))
        if hit is None:
            found.append(None)
            continue
        corners = faces[polygon]
        found.append(corners[int(np.argmin(np.linalg.norm(points[corners] - np.array(hit), axis=1)))])
    return found


def build_map(body, folder):
    points = mesh.vertices(body)
    faces = mesh.body_faces(body)
    tree = BVHTree.FromPolygons(points.tolist(), faces)
    shots = list(map_render.shoot(body, folder).values())
    candidates = [cast(tree, faces, points, *map_render.rays(matrix, marks[:FACE_MESH_LANDMARKS]))
                  for matrix, marks in shots]
    landmarks = {}
    for index in range(FACE_MESH_LANDMARKS):
        picks = sorted({view[index] for view in candidates} - {None})
        if not picks:
            continue
        misses = [np.median([np.linalg.norm(map_render.project(matrix, points[[pick]])[0] - marks[index])
                             for matrix, marks in shots]) for pick in picks]
        if min(misses) <= MAP_TOLERANCE:
            landmarks[str(index)] = int(picks[int(np.argmin(misses))])
    return landmarks


def main():
    body = mesh.default_human()
    with tempfile.TemporaryDirectory() as folder:
        landmarks = build_map(body, Path(folder))
    LANDMARK_MAP_PATH.write_text(json.dumps(landmarks, indent=0) + "\n")
    print(f"wrote {len(landmarks)} landmarks to {LANDMARK_MAP_PATH}")


if __name__ == "__main__":
    main()
