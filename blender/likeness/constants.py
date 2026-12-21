"""Every meaningful number and name of the Blender side, defined once."""

from pathlib import Path

# Where things live.
PACKAGE_DIR = Path(__file__).resolve().parent
BLENDER_DIR = PACKAGE_DIR.parent
REPO_DIR = BLENDER_DIR.parent
VENV_PYTHON = REPO_DIR / ".venv" / "bin" / "python"
MODEL_PATH = REPO_DIR / "models" / "face_landmarker.task"
MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/latest/"
             "face_landmarker.task")
LANDMARK_MAP_PATH = PACKAGE_DIR / "landmark_map.json"

# MPFB2, the MakeHuman extension.
MPFB_MODULE = "bl_ext.blender_org.mpfb"
TARGETS_FOLDER = "targets"
TARGET_SUFFIX = ".target.gz"
SCALE_FACTOR_KEY = "scale_factor"
BODY_GROUP = "body"
# The face's own detail targets, by MakeHuman folder.
FACE_TARGET_FOLDERS = ("head", "nose", "eyes", "mouth", "chin", "cheek", "forehead", "eyebrows")
# Targets that only move the whole face (the camera already does that).
SKIPPED_TARGET_PREFIXES = ("head-trans-",)
# Opposite targets, (negative, positive) name endings, joined into one signed weight.
TARGET_PAIRS = (("decr", "incr"), ("down", "up"), ("in", "out"), ("backward", "forward"),
                ("concave", "convex"), ("compress", "uncompress"))
WEIGHT_LIMIT = 1.0

# The scan file (docs/scan-format.md).
SCAN_JSON = "scan.json"
SCAN_FORMAT = 1
LANDMARK_COUNT = 478
# The first 468 landmarks are the face mesh; the last ten are the irises, which sit on the eyes, not the skin.
FACE_MESH_LANDMARKS = 468
POSE_SIZE = 4
RGB = 3
XYZ = 3

# Axes. MediaPipe's pose maps its canonical face (x to the subject's left, y up, z out of the face) into an
# OpenGL camera (y up, looking down -z); MPFB's head looks down -y with z up; fit's cameras are OpenCV
# (y down, looking down +z).
BLENDER_TO_CANONICAL = ((1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, -1.0, 0.0))
OPENGL_TO_OPENCV = (1.0, -1.0, -1.0)

# The fit.
FIT_ROUNDS = 8
CAMERA_STEPS = 10
WEIGHT_SWEEPS = 200
# Ridge on the weights, against the squared error in normalised image units summed over the landmarks: the
# strongest that still lets the synthetic scan's weights back out; on the real scan it lowers the held-out views'
# error and keeps the weights off their bounds.
REGULARISER = 1e-4
# No landmark lies above the hairline, so the skull's width shows only in the temples' few landmarks (MediaPipe's
# face outline from the brow up to the ears); their squared error counts this many times, or the dense eye and lip
# landmarks outvote them and the head comes out too narrow on top.
CRANIUM_LANDMARKS = (54, 284, 21, 251, 103, 332, 162, 389)
CRANIUM_STRESS = 10.0
# A landmark counts in a view when its vertex's normal turns at least this much toward the camera (cosine).
FACING = 0.0
# Weights smaller than this are left out of the result.
WEIGHT_CUTOFF = 1e-3

# The landmark map's renders of the default human.
MAP_VIEWS = {"front": 0.0, "left": 35.0, "right": -35.0}
MAP_RESOLUTION = 1024
MAP_LENS_MM = 85.0
MAP_SENSOR_MM = 36.0
MAP_DISTANCE = 1.2
# The middle of the face sits this far under the crown (metres, as the comic's character.py).
FACE_BELOW_CROWN = 0.12
# A mapped vertex may miss its landmark by this much (normalised image units, 1.5% of the render).
MAP_TOLERANCE = 0.015
MAP_ENGINE = "BLENDER_WORKBENCH"
MAP_EYES = "eyes/high-poly/high-poly.mhclo"

# Real photos, scans and renders live here, never in the repo.
DATA_DIR = Path.home() / "likeness-data"
HEADS_DIR = DATA_DIR / "heads"
PROOF_DIR = DATA_DIR / "proof"

# The bake: the photos onto the head's UV texture.
FACE_PNG = "face.png"
TEXTURE_SIZE = 2048
# The head is the skin whose every vertex lies above the middle of this joint (the base of the neck).
HEAD_BASE_GROUP = "joint-neck"
# A texel's weight in a view is (cosine of the angle between its normal and the camera) to this power, times the
# view's priority (the front photo first, then the three-quarter ones, then the profiles).
FACING_POWER = 2.0
VIEW_PRIORITY = {"front": 1.0, "three_quarter_left": 0.9, "three_quarter_right": 0.9, "left": 0.8, "right": 0.8}
# A texel counts as seen by a camera when nothing is nearer along its ray: a depth buffer of cells this wide
# (metres on the face) holds the nearest texel, and a texel within this much (metres) of it is visible.
DEPTH_CELL = 0.002
DEPTH_TOLERANCE = 0.004
# Seams between photos are feathered by box blurs of this many texels each way.
FEATHER_TEXELS = 3
FEATHER_PASSES = 2
# A texel seen with at least this total weight takes its colour from the photos, less fades to the skin colour.
FULL_COVERAGE = 0.25
# The skin colour is the median of the photos' colour on texels this close (metres) to these landmarks' vertices,
# MediaPipe's cheeks.
CHEEK_LANDMARKS = (123, 352, 187, 411, 205, 425, 50, 280)
CHEEK_RADIUS = 0.02
# No photo paints the head below this landmark's vertex (MediaPipe's chin): there the photos show collar and beard
# shadow, and the neck takes the skin colour.
CHIN_LANDMARK = 152
UV_EDGE = 1e-6
# Total weight under this counts as none.
NO_WEIGHT = 1e-9

# The material the baked texture goes on.
SKIN_MATERIAL = "Skin from scan"
BASE_COLOR = "Base Color"
BSDF_NODE = "Principled BSDF"
IMAGE_NODE = "ShaderNodeTexImage"
IMAGE_NAME = "face"

# The add-on panel.
PANEL_LABEL = "Face from scan"
PANEL_CATEGORY = "Likeness"
DEFAULT_HEAD_NAME = "head"
SCAN_EXTENSION = ".zip"

# The proof (blender/proof.py).
RIG = "default"
HIDE_HELPERS = "Hide helpers"
# The comic's face controls are mild at full weight; this scales every expression (comic/blender/people.py).
EXPRESSION_INTENSITY = 1.8
# A control that moves a skin vertex further than this (metres) has broken the mesh.
EXPLODED_DISTANCE = 0.1
# An expression that moves nothing by this much (metres) did not take.
MOVED_DISTANCE = 0.001
# Three of the comic's expressions (comic/blender/mz_faces.py): ARKit face control -> weight.
EXPRESSIONS = {
    "angry": {
        "browDownLeft": 0.9, "browDownRight": 0.9, "eyeSquintLeft": 0.45, "eyeSquintRight": 0.45,
        "noseSneerLeft": 0.55, "noseSneerRight": 0.55, "mouthPressLeft": 0.6, "mouthPressRight": 0.6,
        "mouthFrownLeft": 0.45, "mouthFrownRight": 0.45, "cheekSquintLeft": 0.3, "cheekSquintRight": 0.3,
        "jawForward": 0.2,
    },
    "smile": {
        "mouthSmileLeft": 0.45, "mouthSmileRight": 0.45, "cheekSquintLeft": 0.45, "cheekSquintRight": 0.45,
        "eyeSquintLeft": 0.35, "eyeSquintRight": 0.35, "mouthDimpleLeft": 0.2, "mouthDimpleRight": 0.2,
        "jawOpen": 0.03,
    },
    "afraid": {
        "browInnerUp": 1.0, "browOuterUpLeft": 0.6, "browOuterUpRight": 0.6, "eyeWideLeft": 0.9,
        "eyeWideRight": 0.9, "jawOpen": 0.35, "mouthStretchLeft": 0.6, "mouthStretchRight": 0.6,
        "noseSneerLeft": 0.15, "noseSneerRight": 0.15,
    },
}
DEFAULT_POSE = "default"

# The proof's comparison picture and the Jev question about it.
FRONT_VIEW = "front"
# Each half of the picture is this many pixels square; at 800 the picture grew past what OpenRouter takes (HTTP 400).
RENDER_HEIGHT = 560
# The picture is cut to a square this many times the face landmarks' larger extent, the whole head in it.
HEAD_BOX_SCALE = 1.6
RENDER_FILL = (0.4, 0.4, 0.4)
SENSOR_HEIGHT_MM = 24.0
COMPARISON_PNG = "{name}-compare.png"
SCORE_JSON = "{name}-score.json"
JEV_SCRIPT = Path.home() / ".claude" / "skills" / "jev-decisions" / "scripts" / "jev.py"
JEV_PYTHON = "python3"
# The paid decider: on two identical rendered heads it answers 0.83 against Jev's 0.64 (2026-12-20).
JEV_MODEL = "~perplexity/pplx-decider-latest"
# Exit 2 only says the answer is below the skill's own confidence bar; the score is still there.
JEV_USABLE_EXITS = (0, 2)
JEV_IMAGE_REF = "img-1"
JEV_QUESTION = "match"
# Neutral wording: calling one half "a photo" made the model reject even identical heads.
JEV_PROMPT = "Picture A shows two faces side by side. Compare their face shape, nose, eyes and jaw."
JEV_TRUE = "The two faces have the same face shape, nose, eyes and jaw."
JEV_FALSE = "The two faces differ in face shape, nose, eyes or jaw."
# MPFB's brown eyes (the landmark map's) look red in the flat render; their colours keep this much of their
# distance from grey.
EYE_TEXTURE_SUFFIX = "brown_eye.png"
EYE_SATURATION = 0.4
# The front photo's lids may be lowered (looking down at the phone); the proof lowers the head's to match with
# MPFB's ARKit blink targets. Per eye: MediaPipe's corner landmarks and (upper, lower) lid pairs.
BLINK_TARGET = "eyeBlink{eye}"
EYELIDS = {"Right": ((33, 133), ((161, 163), (157, 154))), "Left": ((263, 362), ((388, 390), (384, 381)))}
# Under this score a fit needs fixing; a perfect match scores about 0.83 (owner, 2026-12-20).
JEV_PASS = 0.7
