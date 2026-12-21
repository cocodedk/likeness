"""Ask Jev (the jev-decisions skill's script, through OpenRouter) whether the head matches the photo beside it.
This sends the comparison picture, a real face when the scan is real, to OpenRouter."""

import json
import subprocess
import tempfile
from pathlib import Path

from likeness.constants import (
    JEV_FALSE,
    JEV_IMAGE_REF,
    JEV_MODEL,
    JEV_PROMPT,
    JEV_PYTHON,
    JEV_QUESTION,
    JEV_SCRIPT,
    JEV_TRUE,
    JEV_USABLE_EXITS,
)


def request():
    """The question as the skill reads it: a yes/no (noul) question about the picture, a bare item of the state."""
    return {"state": ["Picture A:", JEV_IMAGE_REF],
            "questions": {JEV_QUESTION: {"type": "noul", "instructions": JEV_PROMPT,
                                         "criteria": {"true": JEV_TRUE, "false": JEV_FALSE}}}}


def command(request_path, image_path):
    return [JEV_PYTHON, str(JEV_SCRIPT), "decide", str(request_path), "--image", f"{JEV_IMAGE_REF}={image_path}",
            "--model", JEV_MODEL]


def score(report):
    """The probability, from Jev's report, that the head matches the photo."""
    return json.loads(report)["decisions"][JEV_QUESTION]["probability"]


def ask(image_path):
    with tempfile.TemporaryDirectory() as folder:
        request_path = Path(folder) / "request.json"
        request_path.write_text(json.dumps(request()))
        done = subprocess.run(command(request_path, image_path), capture_output=True, text=True, check=False)
    if done.returncode not in JEV_USABLE_EXITS:  # 2 only says the answer is below the skill's own confidence bar
        raise RuntimeError(f"Jev gave no answer (exit {done.returncode}): {done.stdout[-500:]}{done.stderr[-500:]}")
    return score(done.stdout)
