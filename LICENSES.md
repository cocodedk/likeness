# Third-party licenses

Likeness itself is licensed MITNC-1.0 (see `LICENSE`). It uses the following work by others.

## Android scanner (`android/`)

- **MediaPipe Face Landmarker model** (`face_landmarker.task`), Google, Apache License 2.0.
  Fetched at build time from `storage.googleapis.com/mediapipe-models` into the app's assets; not committed.
- **MediaPipe Tasks Vision** (`com.google.mediapipe:tasks-vision`), Google, Apache License 2.0.
- **CameraX** (`androidx.camera:camera-camera2`, `camera-lifecycle`, `camera-view`), The Android Open Source
  Project, Apache License 2.0.
- **AndroidX Activity** (`androidx.activity:activity-ktx`) and the AndroidX libraries they bring in, The Android
  Open Source Project, Apache License 2.0.
- **Material Components for Android** (`com.google.android.material:material`), Google, Apache License 2.0: the
  dark Material 3 theme and the scanner's buttons.
- **Kotlin standard library**, JetBrains, Apache License 2.0.
- **Gradle wrapper** (`gradlew`, `gradle-wrapper.jar`), Gradle Inc., Apache License 2.0.
- **JUnit 4** (tests only, not shipped), Eclipse Public License 1.0.

## Blender side (`blender/`)

- **MakeHuman / MPFB shape targets**, MakeHuman team, CC0 1.0.
- **MPFB2** (`bl_ext.blender_org.mpfb`), Joel Palmius and the MakeHuman community, GPL-3.0-or-later. Imported at run
  time from the user's own Blender install; not bundled or copied. Its ARKit face-control shape keys (the
  `faceunits01` pack) are loaded by the proof from the same install.
- **Blender** and its Python API (`bpy`, `mathutils`) with the NumPy it ships, Blender Foundation, GPL; used at run time
  inside Blender, not bundled.
- **Three expressions** (`angry`, `smile`, `afraid`) and their strength factor in `blender/likeness/constants.py`,
  copied from the same author's Unjudgeable comic (`comic/blender/mz_faces.py` and `people.py`).
- **Jev decisions client** (`~/.claude/skills/jev-decisions/scripts/jev.py`), run by `blender/proof.py` from the
  author's own skills folder; not bundled.
- **Vazirmatn** (`website/fonts/`, from `@fontsource-variable/vazirmatn` 5.3.0): the Persian pages' font, SIL Open
  Font License 1.1 (`website/fonts/OFL.txt`).

Apache License 2.0: https://www.apache.org/licenses/LICENSE-2.0
