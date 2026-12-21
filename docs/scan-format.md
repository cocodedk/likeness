# Scan file format

A scan is one zip file, written by the Android app and read by the Blender side.

```
scan.zip
  scan.json
  front.jpg
  left.jpg
  right.jpg
  three_quarter_left.jpg    (optional)
  three_quarter_right.jpg   (optional)
```

`scan.json`:

```json
{
  "format": 1,
  "camera": "back" | "front",
  "views": {
    "front": {
      "image": "front.jpg",
      "width": 3000, "height": 4000,
      "intrinsics": {"fx": 0.0, "fy": 0.0, "cx": 0.0, "cy": 0.0},
      "landmarks": [[x, y, z], ...],
      "pose": [[...4...], [...4...], [...4...], [...4...]],
      "yaw_degrees": 0.0
    }
  }
}
```

- View names: `front`, `left`, `right`, `three_quarter_left`, `three_quarter_right`. `left` is the subject's
  left cheek facing the camera.
- `width`, `height`: the saved JPEG in pixels, upright (EXIF rotation already applied, no EXIF orientation).
- `intrinsics`: pixels, for the saved JPEG. If the camera does not report them, estimate fx = fy from a 65 degree
  vertical field of view, cx, cy at the centre.
- `landmarks`: MediaPipe Face Landmarker's 478 points, x and y normalised to the saved JPEG (0..1, origin top
  left), z as MediaPipe gives it.
- `pose`: MediaPipe's facial transformation matrix, row major.
- `yaw_degrees`: head yaw from the pose, positive when the subject's left cheek turns toward the camera.
