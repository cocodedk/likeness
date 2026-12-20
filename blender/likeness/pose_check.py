"""Does the fitted head still pose? Rig it, then put it in the default pose and in the comic's expressions
(ARKit face controls, as the comic's people.express sets them) and check no vertex is NaN or exploded."""

import bpy
import numpy as np

from likeness import mesh
from likeness.constants import (
    DEFAULT_POSE,
    EXPLODED_DISTANCE,
    EXPRESSION_INTENSITY,
    EXPRESSIONS,
    HIDE_HELPERS,
    MOVED_DISTANCE,
    RIG,
    XYZ,
)


def evaluated(head):
    """World positions of the head's vertices as it is posed now (rig and shape keys applied)."""
    bpy.context.view_layer.update()
    shown = head.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    local = np.empty(len(shown.vertices) * XYZ)
    shown.vertices.foreach_get("co", local)
    matrix = np.array(head.matrix_world)
    return local.reshape(-1, XYZ) @ matrix[:XYZ, :XYZ].T + matrix[:XYZ, XYZ]


def express(head, weights):
    """Set the face controls to weights (control name -> 0..1), all others to zero."""
    controls = {unit for expression in EXPRESSIONS.values() for unit in expression}
    for block in head.data.shape_keys.key_blocks:
        if block.name in controls:
            block.slider_max = EXPRESSION_INTENSITY
            block.value = weights.get(block.name, 0.0) * EXPRESSION_INTENSITY


def check(head):
    """Rig the head and pose it; returns {pose: how far its furthest vertex moved from the head as fitted, in
    metres}. Raises ValueError if a vertex is NaN or exploded, the default pose bends the head, or an expression
    moves nothing."""
    from bl_ext.blender_org.mpfb.services import FaceService, HumanService
    fitted = mesh.vertices(head)
    HumanService.add_builtin_rig(head, RIG)
    FaceService.load_targets(head, load_microsoft_visemes=False, load_arkit_faceunits=True)
    head.modifiers[HIDE_HELPERS].show_viewport = False  # so the evaluated mesh has the base mesh's vertices
    moves = {}
    for pose, weights in {DEFAULT_POSE: {}, **EXPRESSIONS}.items():
        express(head, weights)
        points = evaluated(head)
        if not np.isfinite(points).all():
            raise ValueError(f"{pose}: a vertex is NaN")
        moves[pose] = float(np.linalg.norm(points - fitted, axis=1).max())
        if moves[pose] > EXPLODED_DISTANCE:
            raise ValueError(f"{pose}: a vertex moved {moves[pose]:.3f} m")
        if pose == DEFAULT_POSE and moves[pose] > MOVED_DISTANCE:
            raise ValueError(f"{pose}: the rig bent the head by {moves[pose]:.4f} m")
        if pose != DEFAULT_POSE and moves[pose] <= MOVED_DISTANCE:
            raise ValueError(f"{pose}: moved only {moves[pose]:.4f} m, the expression did not take")
    head.modifiers[HIDE_HELPERS].show_viewport = True
    return moves
