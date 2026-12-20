"""A pinhole camera per photo (OpenCV axes: x right, y down, looking down +z), placed against the head's
world points by Gauss-Newton on the landmarks, starting from MediaPipe's pose."""

from dataclasses import dataclass

import numpy as np

from likeness.constants import BLENDER_TO_CANONICAL, CAMERA_STEPS, OPENGL_TO_OPENCV, XYZ


@dataclass
class Camera:
    rotation: np.ndarray  # (3, 3), world to camera
    translation: np.ndarray  # (3,)
    fx: float
    fy: float
    cx: float
    cy: float


def to_camera(camera, verts):
    return verts @ camera.rotation.T + camera.translation


def project(camera, verts):
    """Pixel coordinates (N, 2) of world points (N, 3) in the camera's image."""
    seen = to_camera(camera, verts)
    return np.column_stack([camera.fx * seen[:, 0] / seen[:, 2] + camera.cx,
                            camera.fy * seen[:, 1] / seen[:, 2] + camera.cy])


def projection_jacobian(camera, seen):
    """d(pixel)/d(camera point), (N, 2, 3)."""
    x, y, z = seen.T
    jacobian = np.zeros((len(seen), 2, XYZ))
    jacobian[:, 0, 0] = camera.fx / z
    jacobian[:, 0, 2] = -camera.fx * x / z ** 2
    jacobian[:, 1, 1] = camera.fy / z
    jacobian[:, 1, 2] = -camera.fy * y / z ** 2
    return jacobian


def skew(vectors):
    """Cross-product matrices, (N, 3, 3)."""
    out = np.zeros((len(vectors), XYZ, XYZ))
    out[:, 0, 1], out[:, 0, 2], out[:, 1, 2] = -vectors[:, 2], vectors[:, 1], -vectors[:, 0]
    return out - out.transpose(0, 2, 1)


def rotation_from(vector):
    """Rodrigues: the rotation turning by |vector| radians about vector."""
    angle = np.linalg.norm(vector)
    if angle == 0.0:
        return np.eye(XYZ)
    k = skew((vector / angle)[None])[0]
    return np.eye(XYZ) + np.sin(angle) * k + (1.0 - np.cos(angle)) * k @ k


def nearest_rotation(matrix):
    u, _, vt = np.linalg.svd(matrix)
    return u @ np.diag([1.0, 1.0, np.linalg.det(u @ vt)]) @ vt


def pose_rotation(pose):
    """MediaPipe's facial transformation matrix as a world (Blender) to OpenCV camera rotation."""
    turned = np.diag(OPENGL_TO_OPENCV) @ nearest_rotation(pose[:XYZ, :XYZ]) @ np.array(BLENDER_TO_CANONICAL)
    return nearest_rotation(turned)


def start(view, verts, seen):
    """The camera from the view's intrinsics and pose rotation, moved so the points' middle lands on the
    landmarks' middle at the distance their spread asks for. seen: pixel landmarks matching verts."""
    k = view.intrinsics
    camera = Camera(pose_rotation(view.pose), np.zeros(XYZ), k["fx"], k["fy"], k["cx"], k["cy"])
    turned = verts @ camera.rotation.T
    middle = turned.mean(axis=0)
    spread = np.sqrt(((turned[:, :2] - middle[:2]) ** 2).sum(axis=1).mean())
    image_spread = np.sqrt(((seen - seen.mean(axis=0)) ** 2).sum(axis=1).mean())
    depth = camera.fx * spread / image_spread
    centre = seen.mean(axis=0)
    ray = np.array([(centre[0] - camera.cx) / camera.fx, (centre[1] - camera.cy) / camera.fy, 1.0])
    camera.translation = depth * ray - middle
    return camera


def refine(camera, verts, seen):
    """Gauss-Newton on the six pose parameters, the intrinsics held."""
    for _ in range(CAMERA_STEPS):
        turned = verts @ camera.rotation.T
        residual = (seen - project(camera, verts)).reshape(-1)
        by_point = projection_jacobian(camera, turned + camera.translation)
        jacobian = np.concatenate([by_point @ -skew(turned), by_point], axis=2).reshape(-1, 2 * XYZ)
        step = np.linalg.lstsq(jacobian, residual, rcond=None)[0]
        camera.rotation = rotation_from(step[:XYZ]) @ camera.rotation
        camera.translation = camera.translation + step[XYZ:]
    return camera
