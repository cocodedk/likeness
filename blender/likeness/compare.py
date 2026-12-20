"""The proof's picture: the fitted head rendered through the front photo's own camera, beside that photo."""

import tempfile
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix

from likeness import map_render, pixels, scan, views
from likeness.constants import (
    EYE_SATURATION,
    EYE_TEXTURE_SUFFIX,
    FRONT_VIEW,
    OPENGL_TO_OPENCV,
    RENDER_FILL,
    RENDER_HEIGHT,
    RGB,
    SENSOR_HEIGHT_MM,
    XYZ,
)


def aim(camera_obj, fitted, view):
    """Make a Blender camera see what the fitted camera of the photo sees, at the photo's field of view."""
    matrix = np.eye(XYZ + 1)
    matrix[:XYZ, :XYZ] = fitted.rotation.T @ np.diag(OPENGL_TO_OPENCV)
    matrix[:XYZ, XYZ] = views.origin(fitted)
    camera_obj.matrix_world = Matrix(matrix.tolist())
    data = camera_obj.data
    data.sensor_fit = "VERTICAL"
    data.sensor_height = SENSOR_HEIGHT_MM
    data.lens = fitted.fy / view.height * SENSOR_HEIGHT_MM
    data.shift_x = -(fitted.cx - view.width / 2) / view.height
    data.shift_y = (fitted.cy - view.height / 2) / view.height


def calm_eyes():
    """MPFB's brown eye texture reads as red in a flat render: pull its colours toward their own grey."""
    for image in bpy.data.images:
        if image.filepath.endswith(EYE_TEXTURE_SUFFIX):
            rgba = np.empty(len(image.pixels), np.float32)
            image.pixels.foreach_get(rgba)
            rgba = rgba.reshape(-1, pixels.CHANNELS)
            grey = rgba[:, :RGB].mean(axis=1, keepdims=True)
            rgba[:, :RGB] = grey + EYE_SATURATION * (rgba[:, :RGB] - grey)
            image.pixels.foreach_set(rgba.ravel())


def render_head(head, fitted, view):
    """(RENDER_HEIGHT, width, 3) the textured head and its eyes, seen as the photo saw the face."""
    camera_obj = map_render.stage(head)
    calm_eyes()
    scene = bpy.context.scene
    scene.display.shading.light = "FLAT"
    scene.display.shading.color_type = "TEXTURE"
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("backdrop")
    scene.world.color = RENDER_FILL
    scene.render.resolution_y = RENDER_HEIGHT
    scene.render.resolution_x = round(RENDER_HEIGHT * view.width / view.height)
    aim(camera_obj, fitted, view)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "head.png"
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        return scan.read_image(path)


def side_by_side(built, out_png_path):
    """Write the head on the left and the scan's front photo on the right, the same size, to one PNG."""
    view = built.scan.views[FRONT_VIEW]
    head = render_head(built.head, built.fit.cameras[FRONT_VIEW], view)
    photo = np.minimum(view.image * views.gains(built.scan)[FRONT_VIEW], 1.0)  # at the texture's exposure
    photo = pixels.resize(photo, head.shape[1], head.shape[0])
    pixels.write_png(out_png_path, np.hstack([head, photo]))
