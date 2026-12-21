# likeness
Android face scanner that turns a person into an MPFB head for Blender

## Blender side

Needs Blender 5.3 with the MPFB2 extension (`bl_ext.blender_org.mpfb`). A scan is the zip the phone writes
(`docs/scan-format.md`). Real scans, textures and proofs live in `~/likeness-data/`, never in this repo.

- **Command line:** `blender --background --python-exit-code 1 --python blender/cli.py -- scan.zip name out_dir`
  fits a head to the scan and writes `name.json` (target weights, the shape of the comic's `DETAILS`), `face.png`
  (the baked skin texture) and `name.blend` (the head, linkable as a library) into `out_dir`.
- **For a comic character:** add `--macro macro.json`, the character's MPFB macro dict (gender, age, muscle, weight,
  proportions, height, race), so the face is fitted on that character's body. Unjudgeable reads `name.json` from
  its `comic/blender/likeness/<Name>.json` and adds it to the character's `DETAILS`; it uses its own flat skin
  inks, so `face.png` is not used there.
- **Add-on panel:** link `blender/likeness` into Blender's add-ons folder
  (`mkdir -p ~/.config/blender/5.3/scripts/addons && ln -s "$PWD/blender/likeness" ~/.config/blender/5.3/scripts/addons/likeness`), enable "Likeness: face from scan",
  then in the 3D view sidebar (N) open the Likeness tab, "Face from scan": pick the scan, name the head, press Build.
  The head appears in the scene and its files go to `~/likeness-data/heads/<name>/`.
- **Proof:** `blender --background --python-exit-code 1 --python blender/proof.py -- scan.zip ...` builds each scan,
  renders the head beside the front photo, asks the decision model (`~perplexity/pplx-decider-latest`, through OpenRouter, so it needs
  `OPENROUTER_API_KEY` and the owner's jev-decisions client at `~/.claude/skills/jev-decisions/scripts/jev.py`,
  which is not bundled; without it the proof cannot ask and its test skips that check) whether they match and records the score, then poses the head in the default pose and three
  of the comic's expressions. Output goes to `~/likeness-data/proof/<scan>/`. The comparison picture, a real face,
  is sent to OpenRouter for the question: it is the one picture that leaves the machine, so run the proof only on
  people who agreed to that.
- **Tests:** `blender --background --factory-startup --python-exit-code 1 --python blender/tests/test_<name>.py` for
  `fit`, `scan`, `bake`, `build` and `proof`. The landmark map needs a Python 3.12 venv with MediaPipe, see
  `blender/likeness/detect.py`; the tests do not.
