"""The 3D view sidebar panel "Face from scan": a scan file, a name and one Build button."""

import bpy

from likeness.constants import (
    DEFAULT_HEAD_NAME,
    HEADS_DIR,
    PANEL_CATEGORY,
    PANEL_LABEL,
    SCAN_EXTENSION,
)


class LIKENESS_OT_build(bpy.types.Operator):
    bl_idname = "likeness.build"
    bl_label = "Build"
    bl_description = "Fit a head to the scan, bake its photos onto it and save it"

    def execute(self, context):
        scene = context.scene
        if not scene.likeness_scan or not scene.likeness_name:
            self.report({"ERROR"}, "Pick a scan file and give the head a name")
            return {"CANCELLED"}
        # numpy and MPFB load on the first click, not when Blender starts
        from likeness import build
        out_dir = HEADS_DIR / scene.likeness_name
        build.build(bpy.path.abspath(scene.likeness_scan), scene.likeness_name, out_dir)
        self.report({"INFO"}, f"Saved {out_dir}")
        return {"FINISHED"}


class LIKENESS_PT_face_from_scan(bpy.types.Panel):
    bl_label = PANEL_LABEL
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = PANEL_CATEGORY

    def draw(self, context):
        self.layout.prop(context.scene, "likeness_scan")
        self.layout.prop(context.scene, "likeness_name")
        self.layout.operator(LIKENESS_OT_build.bl_idname)


CLASSES = (LIKENESS_OT_build, LIKENESS_PT_face_from_scan)


def register():
    bpy.types.Scene.likeness_scan = bpy.props.StringProperty(
        name="Scan", subtype="FILE_PATH", description=f"The scan file from the phone ({SCAN_EXTENSION})")
    bpy.types.Scene.likeness_name = bpy.props.StringProperty(
        name="Name", default=DEFAULT_HEAD_NAME, description="The head's name; its files go in a folder of that name")
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
    del bpy.types.Scene.likeness_name
    del bpy.types.Scene.likeness_scan
