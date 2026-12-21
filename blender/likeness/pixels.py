"""Pictures as (height, width, 3) float arrays, top row first (as scan.read_image reads them)."""

import bpy
import numpy as np

from likeness.constants import RGB

CHANNELS = 4


def to_picture(image):
    """A Blender image holding the array (Blender's first row is the bottom one)."""
    height, width = image.shape[:2]
    picture = bpy.data.images.new("pixels", width, height, alpha=False)
    rgba = np.ones((height, width, CHANNELS), np.float32)
    rgba[:, :, :RGB] = image[::-1]
    picture.pixels.foreach_set(rgba.ravel())
    return picture


def write_png(path, image):
    picture = to_picture(image)
    picture.filepath_raw = str(path)
    picture.file_format = "PNG"
    picture.save()
    bpy.data.images.remove(picture)


def resize(image, width, height):
    """The array scaled to width x height by Blender's own resampling."""
    picture = to_picture(image)
    picture.scale(width, height)
    flat = np.empty(width * height * CHANNELS, np.float32)
    picture.pixels.foreach_get(flat)
    bpy.data.images.remove(picture)
    return flat.reshape(height, width, CHANNELS)[::-1, :, :RGB].copy()
