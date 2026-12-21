"""The proof, for each scan given (issue #1):

    blender --background --python-exit-code 1 --python blender/proof.py -- scan.zip [scan.zip ...]

Builds the head from the scan, renders it beside the scan's front photo, asks Jev whether they match, records the
score, then poses the head in the default pose and three of the comic's expressions. Everything goes under
~/likeness-data/proof/<scan's file name>/. The comparison picture, a real face, goes to OpenRouter for Jev.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy

from likeness import build, compare, judge, pose_check
from likeness.constants import (
    COMPARISON_PNG,
    JEV_MODEL,
    JEV_PASS,
    PROOF_DIR,
    SCORE_JSON,
)


def prove(scan_path, out_root=PROOF_DIR, ask=judge.ask):
    """Prove one scan; returns whether Jev's score reached JEV_PASS. ask(png path) -> score."""
    name = Path(scan_path).stem
    out = Path(out_root) / name
    bpy.ops.wm.read_factory_settings(use_empty=True)  # each scan gets a bare scene
    built = build.build(scan_path, name, out)
    picture = out / COMPARISON_PNG.format(name=name)
    compare.side_by_side(built, picture)
    score = ask(picture)
    record = {"scan": name, "model": JEV_MODEL, "score": score, "passed": score >= JEV_PASS}
    record_path = out / SCORE_JSON.format(name=name)
    record_path.write_text(json.dumps(record, indent=2))  # the score is kept even if a pose then breaks
    record["moves"] = pose_check.check(built.head)
    record_path.write_text(json.dumps(record, indent=2))
    print(f"{name}: Jev {score:.2f} ({'ok' if record['passed'] else 'fix the fit'}), poses {record['moves']}")
    return record["passed"]


def main():
    scans = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not scans:
        raise SystemExit(__doc__)
    results = [prove(scan_path) for scan_path in scans]
    if not all(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
