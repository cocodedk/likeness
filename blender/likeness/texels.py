"""The head's UV texture as 3D: for every texel the head's UV layout covers, the point on the (fitted) head it
shows and the surface normal there. Texel rows run top first, like an image: row 0 is v = 1."""

from dataclasses import dataclass

import numpy as np

from likeness import mesh
from likeness.constants import HEAD_BASE_GROUP, UV_EDGE, XYZ


@dataclass
class Surface:
    size: int  # the texture is size x size
    flat: np.ndarray  # (T,) row-major index of each covered texel
    points: np.ndarray  # (T, 3) world position on the head
    normals: np.ndarray  # (T, 3) unit normal there


def vertex_normals(obj, points):
    """Area-weighted vertex normals of the whole mesh as shaped by points (N, 3)."""
    triangles = np.empty(len(obj.data.loop_triangles) * XYZ, np.int32)
    obj.data.loop_triangles.foreach_get("vertices", triangles)
    triangles = triangles.reshape(-1, XYZ)
    a, b, c = (points[triangles[:, k]] for k in range(XYZ))
    face = np.cross(b - a, c - a)
    normals = np.zeros_like(points)
    for k in range(XYZ):
        np.add.at(normals, triangles[:, k], face)
    return normals / np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)


def head_triangles(obj, points):
    """(vertex indices (K, 3), uv (K, 3, 2)) of the head's skin triangles: the skin polygons wholly above the
    middle of the neck joint. uv is in texel units of a unit square, v flipped so row 0 is the top."""
    skin = {i for face in mesh.body_faces(obj) for i in face}
    joint = obj.vertex_groups[HEAD_BASE_GROUP].index
    base = np.mean([points[v.index, 2] for v in obj.data.vertices if any(g.group == joint for g in v.groups)])
    loops = np.empty(len(obj.data.loops) * 2, np.float64)
    obj.data.uv_layers.active.data.foreach_get("uv", loops)
    loops = loops.reshape(-1, 2) * (1.0, -1.0) + (0.0, 1.0)
    verts, uvs = [], []
    for poly in obj.data.polygons:
        ids = list(poly.vertices)
        if all(i in skin and points[i, 2] >= base for i in ids):
            for k in range(1, len(ids) - 1):  # a fan of triangles
                verts.append((ids[0], ids[k], ids[k + 1]))
                uvs.append(loops[[poly.loop_start, poly.loop_start + k, poly.loop_start + k + 1]])
    return np.array(verts), np.array(uvs)


def rasterise(uvs, size):
    """Which triangle covers each texel and where: (triangle index or -1 (size*size,), barycentric (size*size, 3))."""
    owner = np.full(size * size, -1)
    bary = np.zeros((size * size, 3))
    for k, (a, b, c) in enumerate(uvs * size):
        low = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)).astype(int), 0)
        high = np.minimum(np.ceil(np.maximum(np.maximum(a, b), c)).astype(int), size)
        xs, ys = np.meshgrid(np.arange(low[0], high[0]) + 0.5, np.arange(low[1], high[1]) + 0.5)
        corner = np.array([[b[0] - a[0], c[0] - a[0]], [b[1] - a[1], c[1] - a[1]]])
        area = np.linalg.det(corner)
        if area == 0.0:
            continue
        along = np.linalg.inv(corner) @ np.stack([(xs - a[0]).ravel(), (ys - a[1]).ravel()])
        weights = np.vstack([1.0 - along.sum(axis=0), along])
        inside = (weights >= -UV_EDGE).all(axis=0)
        flat = (ys.ravel()[inside].astype(int) * size + xs.ravel()[inside].astype(int))
        owner[flat] = k
        bary[flat] = weights[:, inside].T
    return owner, bary


def surface(obj, size):
    """The head's texels as points and normals on the head as it is now (shape keys mixed in)."""
    points = mesh.vertices(obj)
    normals = vertex_normals(obj, points)
    verts, uvs = head_triangles(obj, points)
    owner, bary = rasterise(uvs, size)
    flat = np.flatnonzero(owner >= 0)
    corners = verts[owner[flat]]
    weights = bary[flat][:, :, None]
    shown = (points[corners] * weights).sum(axis=1)
    turned = (normals[corners] * weights).sum(axis=1)
    return Surface(size, flat, shown, turned / np.linalg.norm(turned, axis=1, keepdims=True))
