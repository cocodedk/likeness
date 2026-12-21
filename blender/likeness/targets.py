"""MPFB's face detail targets as vertex deltas at chosen vertices, opposite targets joined into one signed
weight: a positive weight is the positive target's, a negative one the negative target's, at its size."""

import gzip
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from likeness.constants import (
    FACE_TARGET_FOLDERS,
    SCALE_FACTOR_KEY,
    SKIPPED_TARGET_PREFIXES,
    TARGET_PAIRS,
    TARGET_SUFFIX,
    TARGETS_FOLDER,
    WEIGHT_LIMIT,
    XYZ,
)


@dataclass
class Targets:
    positive: list  # target name ("nose/nose-scale-horiz-incr") per weight
    negative: list  # its opposite's name, or None for a target that only goes one way
    rises: np.ndarray  # (K, M, 3) world deltas of the positive targets at the chosen vertices
    falls: np.ndarray  # (K, M, 3) the negative targets' deltas, zero where there is none
    lowest: np.ndarray  # (K,) the weights' lower bounds, -1 for a pair, 0 for a single target

    def deltas(self, weights):
        """(K, M, 3): each weight's delta per unit of it, on the side its sign is on."""
        return np.where((weights < 0)[:, None, None], -self.falls, self.rises)

    def named(self, weights):
        """The weights in the DETAILS shape: target name -> weight, for the side each sign is on."""
        return {(self.negative[k] if w < 0 else self.positive[k]): abs(float(w)) for k, w in enumerate(weights)}


def read_target(path, rows, scale):
    """A target's deltas at the chosen vertices (rows: vertex index -> row) in Blender's local axes."""
    deltas = np.zeros((len(rows), XYZ))
    with gzip.open(path, "rt") as lines:
        for line in lines:
            parts = line.split()
            if parts and parts[0].isdigit() and int(parts[0]) in rows:
                x, y, z = map(float, parts[1:XYZ + 1])
                deltas[rows[int(parts[0])]] = (x, -z, y)  # MakeHuman's XZY order, -Y, as MPFB loads it
    return deltas * scale


def pairs(folder):
    """(positive name, negative name or None) for every target in the folder, opposites joined."""
    names = sorted(p.name[:-len(TARGET_SUFFIX)] for p in folder.glob(f"*{TARGET_SUFFIX}"))
    names = [n for n in names if not n.startswith(SKIPPED_TARGET_PREFIXES)]
    taken, found = set(), []
    for name in names:
        for low, high in TARGET_PAIRS:
            stem = name.removesuffix(f"-{high}")
            if stem != name and f"{stem}-{low}" in names:
                found.append((name, f"{stem}-{low}"))
                taken.update((name, f"{stem}-{low}"))
    return found + [(n, None) for n in names if n not in taken]


def load(head_obj, vertex_indices):
    """The face targets that move any of the vertices, as world deltas there."""
    from bl_ext.blender_org.mpfb.entities.objectproperties import (
        GeneralObjectProperties,
    )
    from bl_ext.blender_org.mpfb.services import LocationService
    root = Path(LocationService.get_mpfb_data(TARGETS_FOLDER))
    scale = GeneralObjectProperties.get_value(SCALE_FACTOR_KEY, entity_reference=head_obj)
    linear = np.array(head_obj.matrix_world)[:XYZ, :XYZ]
    unique, back = np.unique(vertex_indices, return_inverse=True)
    rows = {int(v): row for row, v in enumerate(unique)}

    def deltas(name):
        return (read_target(root / folder / f"{name}{TARGET_SUFFIX}", rows, scale) @ linear.T)[back]

    positive, negative, rises, falls = [], [], [], []
    for folder in FACE_TARGET_FOLDERS:
        for high, low in pairs(root / folder):
            rise = deltas(high)
            fall = deltas(low) if low else np.zeros_like(rise)
            if rise.any() or fall.any():
                positive.append(f"{folder}/{high}")
                negative.append(f"{folder}/{low}" if low else None)
                rises.append(rise)
                falls.append(fall)
    lowest = np.array([-WEIGHT_LIMIT if n else 0.0 for n in negative])
    return Targets(positive, negative, np.array(rises), np.array(falls), lowest)
