"""Likeness: a face from a phone scan, as an MPFB head. Installed as a Blender add-on it adds the sidebar panel
"Face from scan" (panel.py); the rest of the package (scan, fit, bake, build) is plain modules."""

bl_info = {
    "name": "Likeness: face from scan",
    "author": "cocodedk",
    "version": (0, 1, 0),
    "blender": (4, 2, 0),
    "location": "3D View > Sidebar > Likeness",
    "description": "Fit an MPFB head to a phone face scan and bake its photos onto it",
    "category": "Add Mesh",
}


def register():
    from likeness import panel
    panel.register()


def unregister():
    from likeness import panel
    panel.unregister()
