"""The proof's picture: the fitted head rendered through the front photo's own camera, beside that photo."""

import tempfile
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix

from likeness import fit, map_render, pixels, scan, views
from likeness.constants import (
    BLINK_TARGET,
    EYE_SATURATION,
    EYE_TEXTURE_SUFFIX,
    EYELIDS,
    FRONT_VIEW,
    HEAD_BOX_SCALE,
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


def openness(view, eye):
    """How open an eye is in a photo: its lids' mean gap over its width (MediaPipe's landmarks)."""
    def at(mark):
        return view.landmarks[mark, :2] * (view.width, view.height)
    corners, gaps = EYELIDS[eye]
    width = np.linalg.norm(at(corners[0]) - at(corners[1]))
    gap = np.mean([np.linalg.norm(at(upper) - at(lower)) for upper, lower in gaps])
    return gap / width if width > 0 else 0.0


def blinks(scan_):
    """Per eye, how far the front photo's lids are lowered against the other photos': 0 as open as there, 1 shut."""
    front = scan_.views[FRONT_VIEW]
    others = [view for name, view in scan_.views.items() if name != FRONT_VIEW]
    def lowered(eye):
        usual = np.median([openness(v, eye) for v in others])
        amount = 1 - openness(front, eye) / usual if usual > 0 else 0.0
        return float(np.clip(amount, 0, 1)) if np.isfinite(amount) else 0.0
    return {eye: lowered(eye) for eye in EYELIDS}


def render_head(head, fitted, view, scale, blink):
    """The textured head and its eyes, seen as the photo saw the face, at scale times the photo's size, the lids
    lowered as blink says (eye -> 0..1)."""
    from bl_ext.blender_org.mpfb.services import TargetService
    lids = []
    try:
        for eye, amount in blink.items():
            lids.append(TargetService.load_target(head, TargetService.target_full_path(BLINK_TARGET.format(eye=eye)),
                                                  weight=amount))
        return render_scene(head, fitted, view, scale)
    finally:
        for key in lids:  # the head keeps no expression, also when the render fails
            head.shape_key_remove(key)


def render_scene(head, fitted, view, scale):
    camera_obj = map_render.stage(head)
    calm_eyes()
    scene = bpy.context.scene
    scene.display.shading.light = "FLAT"
    scene.display.shading.color_type = "TEXTURE"
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("backdrop")
    scene.world.color = RENDER_FILL
    scene.render.resolution_x, scene.render.resolution_y = round(view.width * scale), round(view.height * scale)
    aim(camera_obj, fitted, view)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "head.png"
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        return scan.read_image(path)


def head_box(view):
    """((left, top), half size) in photo pixels: a square around the face's landmarks, big enough for the head."""
    marks = fit.landmark_map()[0]
    points = view.landmarks[marks, :2] * (view.width, view.height)
    low, high = points.min(axis=0), points.max(axis=0)
    half = HEAD_BOX_SCALE * (high - low).max() / 2
    return (low + high) / 2 - half, half


def side_by_side(built, out_png_path):
    """Write the head on the left and the scan's front photo on the right, both cut to the head and RENDER_HEIGHT
    square, to one PNG."""
    view = built.scan.views[FRONT_VIEW]
    corner, half = head_box(view)
    scale = RENDER_HEIGHT / (2 * half)
    head = render_head(built.head, built.fit.cameras[FRONT_VIEW], view, scale, blinks(built.scan))
    photo = np.minimum(view.image * views.gains(built.scan)[FRONT_VIEW], 1.0)  # at the texture's exposure
    photo = pixels.resize(photo, head.shape[1], head.shape[0])
    short = [(0, max(0, RENDER_HEIGHT - size)) for size in head.shape[:2]] + [(0, 0)]
    head, photo = np.pad(head, short, constant_values=RENDER_FILL[0]), np.pad(photo, short)  # a small photo
    height, width = head.shape[:2]
    left = int(np.clip(round(corner[0] * scale), 0, width - RENDER_HEIGHT))
    top = int(np.clip(round(corner[1] * scale), 0, height - RENDER_HEIGHT))
    cut = (slice(top, top + RENDER_HEIGHT), slice(left, left + RENDER_HEIGHT))
    pixels.write_png(out_png_path, np.hstack([head[cut], photo[cut]]))
