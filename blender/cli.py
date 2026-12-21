"""Scan to head from the command line (writes name.json, face.png and name.blend into out_dir):

    blender --background --python-exit-code 1 --python blender/cli.py -- scan.zip name out_dir [--macro macro.json]

macro.json holds a comic character's MPFB macro dict (gender, age, muscle, weight, proportions, height, race); the
face is fitted on that body.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from likeness import build


def main():
    parser = argparse.ArgumentParser(prog="blender --background --python blender/cli.py --")
    parser.add_argument("scan", help="the scan file (docs/scan-format.md)")
    parser.add_argument("name", help="the head's name")
    parser.add_argument("out_dir", help="where name.json, face.png and name.blend go")
    parser.add_argument("--macro", help="a json file with the character's MPFB macro dict")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    macro = json.loads(Path(args.macro).read_text()) if args.macro else None
    built = build.build(args.scan, args.name, args.out_dir, macro)
    print(f"{args.name}: {len(built.fit.weights)} target weights, saved in {args.out_dir}")


if __name__ == "__main__":
    main()
