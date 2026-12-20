"""The MPFB head's own vertices, in base-mesh order (no modifier, so helper vertices keep their indices)."""

import addon_utils
import bpy
import numpy as np

from likeness.constants import BODY_GROUP, MPFB_MODULE, XYZ


def enable_mpfb():
    addon_utils.enable(MPFB_MODULE, default_set=True)


def default_human():
    """A fresh scene holding MPFB's default human."""
    enable_mpfb()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    enable_mpfb()
    from bl_ext.blender_org.mpfb.services import HumanService
    return HumanService.create_human()


def _coords(points):
    flat = np.empty(len(points) * XYZ, np.float64)
    points.foreach_get("co", flat)
    return flat.reshape(-1, XYZ)


def vertices(obj):
    """World positions with the shape keys mixed in, as the head looks."""
    keys = obj.data.shape_keys
    if keys is None:
        local = _coords(obj.data.vertices)
    else:
        local = _coords(keys.reference_key.data)
        for key in keys.key_blocks:
            if key != keys.reference_key and not key.mute and key.value:
                local += key.value * (_coords(key.data) - _coords(key.relative_key.data))
    matrix = np.array(obj.matrix_world)
    return local @ matrix[:3, :3].T + matrix[:3, 3]


def normals(obj):
    """World vertex normals of the mesh's base shape."""
    flat = np.empty(len(obj.data.vertices) * XYZ, np.float64)
    obj.data.vertices.foreach_get("normal", flat)
    turned = flat.reshape(-1, XYZ) @ np.array(obj.matrix_world)[:3, :3].T
    return turned / np.linalg.norm(turned, axis=1, keepdims=True)


def body_faces(obj):
    """The polygons of the visible skin (all corners in the body group), as vertex index lists."""
    group = obj.vertex_groups[BODY_GROUP].index
    skin = {v.index for v in obj.data.vertices if any(g.group == group for g in v.groups)}
    return [list(p.vertices) for p in obj.data.polygons if all(i in skin for i in p.vertices)]
