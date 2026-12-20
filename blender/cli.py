"""Scan to head from the command line (writes name.json, face.png and name.blend into out_dir):

    blender --background --python-exit-code 1 --python blender/cli.py -- scan.zip name out_dir
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from likeness import build


def main():
    parser = argparse.ArgumentParser(prog="blender --background --python blender/cli.py --")
    parser.add_argument("scan", help="the scan file (docs/scan-format.md)")
    parser.add_argument("name", help="the head's name")
    parser.add_argument("out_dir", help="where name.json, face.png and name.blend go")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    built = build.build(args.scan, args.name, args.out_dir)
    print(f"{args.name}: {len(built.fit.weights)} target weights, saved in {args.out_dir}")


if __name__ == "__main__":
    main()
