"""Headless: blender --background --factory-startup --python-exit-code 1 --python blender/tests/test_build.py"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy
import numpy as np
import photos
import synthetic

from likeness import mesh, scan

CLI = Path(__file__).resolve().parents[1] / "cli.py"
NAME = "test-head"
TRUTH = photos.FACE
SKIN = (0.8, 0.6, 0.5)
WEIGHT_TOLERANCE = 0.1
# The photos went through JPEG on their way into the scan.
COLOUR_TOLERANCE = 0.05
# Blender keeps the macro sliders as 32-bit floats.
MACRO_TOLERANCE = 1e-6


def write_scan(folder):
    body = mesh.default_human()
    made, cameras = synthetic.make_scan(body, TRUTH)
    shrunk, _ = photos.painted(made, cameras, photos.flat(SKIN))
    path = Path(folder) / "scan.zip"
    photos.write_zip(shrunk, path)
    return path


def check_saved(out):
    """name.json holds the weights, face.png the skin, name.blend a head of that name."""
    weights = json.loads((out / f"{NAME}.json").read_text())
    for name, weight in TRUTH.items():
        assert abs(weights.get(name, 0.0) - weight) < WEIGHT_TOLERANCE, (name, weight, weights)
    face = scan.read_image(out / "face.png")
    assert np.abs(face - SKIN).max() < COLOUR_TOLERANCE, np.abs(face - SKIN).max()
    with bpy.data.libraries.load(str(out / f"{NAME}.blend")) as (found, _):
        assert found.objects == [NAME], found.objects


def test_the_command_line_builds_a_head():
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "out"
        run = subprocess.run([bpy.app.binary_path, "--background", "--factory-startup", "--python-exit-code", "1",
                              "--python", str(CLI), "--", str(write_scan(folder)), NAME, str(out)],
                             capture_output=True, text=True, check=False)
        assert run.returncode == 0, run.stdout[-2000:] + run.stderr[-2000:]
        check_saved(out)


def test_the_panel_builds_a_head():
    import likeness
    from likeness import panel
    with tempfile.TemporaryDirectory() as folder:
        path = write_scan(folder)
        likeness.register()
        panel.HEADS_DIR = Path(folder) / "heads"
        bpy.context.scene.likeness_scan = str(path)
        bpy.context.scene.likeness_name = NAME
        assert bpy.ops.likeness.build() == {"FINISHED"}
        check_saved(panel.HEADS_DIR / NAME)
        bpy.context.scene.likeness_scan = ""
        try:
            bpy.ops.likeness.build()
        except RuntimeError:
            pass
        else:
            raise AssertionError("the panel built a head without a scan")
    likeness.unregister()
    assert not hasattr(bpy.types.Scene, "likeness_scan") and not hasattr(bpy.types, "LIKENESS_OT_build")


def test_a_head_takes_the_characters_body_settings():
    from likeness import build
    character = {"gender": 1.0, "age": 0.71, "race": {"caucasian": 0.85, "asian": 0.1, "african": 0.05}}
    head = build.new_human(character)  # enables MPFB, which must come before importing from it
    from bl_ext.blender_org.mpfb.entities.objectproperties import HumanObjectProperties
    age = HumanObjectProperties.get_value("age", entity_reference=head)
    assert abs(age - character["age"]) < MACRO_TOLERANCE, age


def main():
    tests = [test for name, test in sorted(globals().items()) if name.startswith("test_")]
    for test in tests:
        test()
        print(f"passed {test.__name__}")
    print(f"{len(tests)} tests passed")


main()
