"""Render the default human's face from the landmark map's views and find MediaPipe's landmarks on them."""

import json
import math
import subprocess

import bpy
import numpy as np
from mathutils import Vector

from likeness import mesh
from likeness.constants import (
    BLENDER_DIR,
    FACE_BELOW_CROWN,
    MAP_DISTANCE,
    MAP_ENGINE,
    MAP_EYES,
    MAP_LENS_MM,
    MAP_RESOLUTION,
    MAP_SENSOR_MM,
    MAP_VIEWS,
    VENV_PYTHON,
)

DETECT_MODULE = "likeness.detect"
RENDER_FORMAT = "PNG"


def face_centre(body):
    crown = mesh.vertices(body)[:, 2].max()
    return Vector((0.0, 0.0, crown - FACE_BELOW_CROWN))


def stage(body):
    """Eyes in the head (MediaPipe wants them), a camera, and the render settings. Returns the camera."""
    from bl_ext.blender_org.mpfb.services import HumanService, LocationService
    HumanService.add_mhclo_asset(LocationService.get_user_data(MAP_EYES), body, asset_type="Eyes",
                                 material_type="MAKESKIN")
    scene = bpy.context.scene
    scene.render.engine = MAP_ENGINE
    scene.render.resolution_x = scene.render.resolution_y = MAP_RESOLUTION
    scene.render.image_settings.file_format = RENDER_FORMAT
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    camera.data.lens, camera.data.sensor_width = MAP_LENS_MM, MAP_SENSOR_MM
    camera.data.sensor_fit = "HORIZONTAL"
    scene.collection.objects.link(camera)
    scene.camera = camera
    return camera


def aim(camera, centre, yaw_degrees):
    """Put the camera in front of the face, turned yaw degrees toward the subject's left cheek."""
    yaw = math.radians(yaw_degrees)
    camera.location = centre + MAP_DISTANCE * Vector((math.sin(yaw), -math.cos(yaw), 0.0))
    camera.rotation_euler = (centre - camera.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()


def rays(matrix, points):
    """World rays (origin, unit directions) from a camera (matrix_world) through normalised image points
    (x right, y down)."""
    focal = MAP_LENS_MM / MAP_SENSOR_MM
    local = np.column_stack([(points[:, 0] - 0.5) / focal, (0.5 - points[:, 1]) / focal, -np.ones(len(points))])
    directions = local @ matrix[:3, :3].T
    return matrix[:3, 3], directions / np.linalg.norm(directions, axis=1, keepdims=True)


def project(matrix, points):
    """Normalised image points of world points, seen by a camera (matrix_world)."""
    inverse = np.linalg.inv(matrix)
    seen = points @ inverse[:3, :3].T + inverse[:3, 3]
    focal = MAP_LENS_MM / MAP_SENSOR_MM
    return np.column_stack([0.5 - focal * seen[:, 0] / seen[:, 2], 0.5 + focal * seen[:, 1] / seen[:, 2]])


def detect(paths):
    """MediaPipe's landmarks per image path (normalised), run in the repo's venv."""
    done = subprocess.run([str(VENV_PYTHON), "-m", DETECT_MODULE, *map(str, paths)], cwd=BLENDER_DIR,
                          capture_output=True, text=True, check=True)
    return json.loads(done.stdout.strip().splitlines()[-1])


def shoot(body, folder):
    """Render every map view into folder; returns {view: (camera matrix_world, normalised landmarks (478, 2))}."""
    camera = stage(body)
    centre = face_centre(body)
    paths, matrices = {}, {}
    for view, yaw in MAP_VIEWS.items():
        aim(camera, centre, yaw)
        matrices[view] = np.array(camera.matrix_world)
        paths[view] = folder / f"{view}.png"
        bpy.context.scene.render.filepath = str(paths[view])
        bpy.ops.render.render(write_still=True)
    marks = detect(paths.values())
    shots = {}
    for view, path in paths.items():
        if marks[str(path)] is None:
            raise RuntimeError(f"MediaPipe found no face in the {view} render ({path})")
        shots[view] = matrices[view], np.array(marks[str(path)])[:, :2]
    return shots
