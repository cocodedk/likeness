package com.cocode.likeness

import kotlin.math.atan2

/** MediaPipe's facial transformation matrix, turned into scan.json's row-major rows and a head yaw. */
object HeadPose {
    /** MediaPipe hands the 4x4 matrix over column major; scan.json wants rows. */
    fun rowsFromColumnMajor(m: FloatArray): List<FloatArray> {
        val n = Constants.POSE_SIZE
        require(m.size == n * n) { "pose must have ${n * n} values" }
        return List(n) { row -> FloatArray(n) { col -> m[col * n + row] } }
    }

    /**
     * Yaw in degrees, positive when the subject's left cheek turns toward the camera. The face looks along
     * the model's +z, so its direction in camera space is the rotation's third column; looking toward
     * the camera's -x (image left) shows the left cheek.
     */
    fun yawDegrees(rows: List<FloatArray>): Float {
        val x = rows[0][2]
        val z = rows[2][2]
        return Math.toDegrees(atan2(-x, z).toDouble()).toFloat()
    }
}
