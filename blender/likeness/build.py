"""Scan to head: fit the face targets, shape a fresh MPFB human with them, bake the photos onto it and save
name.json (the weights, in the comic's DETAILS shape), face.png and name.blend (the head, its shape keys and
its skin material, as a library the comic can link)."""

import json
from dataclasses import dataclass
from pathlib import Path

import bpy

from likeness import bake, fit, mesh
from likeness import scan as scans
from likeness.constants import (
    BASE_COLOR,
    BSDF_NODE,
    FACE_PNG,
    IMAGE_NAME,
    IMAGE_NODE,
    SKIN_MATERIAL,
    TARGET_SUFFIX,
    TARGETS_FOLDER,
)


@dataclass
class Built:
    head: object  # the head's Blender object, in the current scene
    scan: scans.Scan
    fit: fit.Fit


def new_human(macro=None):
    """An MPFB human in the current scene, which is left as it is: on macro's body settings (MPFB's macro dict:
    gender, age, muscle, weight, proportions, height and race), or on MPFB's defaults without one."""
    mesh.enable_mpfb()
    from bl_ext.blender_org.mpfb.services import HumanService
    return HumanService.create_human(macro_detail_dict=macro)


def shape(head, weights):
    """Load the weighted targets onto the head as shape keys (as MPFB does); returns the keys."""
    from bl_ext.blender_org.mpfb.services import LocationService, TargetService
    root = Path(LocationService.get_mpfb_data(TARGETS_FOLDER))
    return [TargetService.load_target(head, str(root / f"{name}{TARGET_SUFFIX}"), weight=weight)
            for name, weight in weights.items()]


def dress(head, face_png):
    """Give the head a skin material showing the baked texture; the picture is packed into the .blend."""
    picture = bpy.data.images.load(str(face_png))
    picture.name = IMAGE_NAME
    picture.pack()
    material = bpy.data.materials.new(SKIN_MATERIAL)
    material.use_nodes = True
    texture = material.node_tree.nodes.new(IMAGE_NODE)
    texture.image = picture
    material.node_tree.links.new(texture.outputs["Color"], material.node_tree.nodes[BSDF_NODE].inputs[BASE_COLOR])
    head.data.materials.append(material)


def build(scan_path, name, out_dir, macro=None):
    """The face is fitted on top of macro's body settings, so a comic character built on the same macro dict and
    then name.json's weights gets the scanned face."""
    if not name or Path(name).name != name or name in (".", ".."):
        raise ValueError(f"the head's name must be a plain file name, not {name!r}")
    if name in bpy.data.objects:  # Blender would save the new head as name.001
        raise ValueError(f"this Blender file already holds an object named {name!r}: pick another name")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    scan = scans.load(scan_path)
    head = new_human(macro)
    head.name = name
    result = fit.fit(scan, head)
    shape(head, result.weights)
    bake.bake(scan, head, result, out / FACE_PNG)
    dress(head, out / FACE_PNG)
    (out / f"{name}.json").write_text(json.dumps(result.weights, indent=2, sort_keys=True))
    bpy.data.libraries.write(str(out / f"{name}.blend"), {head}, fake_user=True)
    return Built(head, scan, result)
