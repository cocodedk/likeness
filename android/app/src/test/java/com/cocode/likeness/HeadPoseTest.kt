package com.cocode.likeness

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Test
import kotlin.math.cos
import kotlin.math.sin

class HeadPoseTest {
    /** Column-major rotation about the camera's y axis by [degrees], translated by (1, 2, -40), as MediaPipe hands it over. */
    private fun turned(degrees: Double): FloatArray {
        val a = Math.toRadians(degrees)
        val c = cos(a).toFloat()
        val s = sin(a).toFloat()
        return floatArrayOf(c, 0f, -s, 0f, 0f, 1f, 0f, 0f, s, 0f, c, 0f, 1f, 2f, -40f, 1f)
    }

    @Test fun columnMajorBecomesRows() {
        val rows = HeadPose.rowsFromColumnMajor(turned(0.0))
        assertArrayEquals(floatArrayOf(1f, 0f, 0f, 1f), rows[0], 0f)
        assertArrayEquals(floatArrayOf(0f, 1f, 0f, 2f), rows[1], 0f)
        assertArrayEquals(floatArrayOf(0f, 0f, 1f, -40f), rows[2], 0f)
        assertArrayEquals(floatArrayOf(0f, 0f, 0f, 1f), rows[3], 0f)
    }

    @Test fun noseTowardImageLeftShowsLeftCheek() {
        // Rotating by -60 about y points the face's +z toward the camera's -x: the left cheek turns to the camera.
        assertEquals(60f, HeadPose.yawDegrees(HeadPose.rowsFromColumnMajor(turned(-60.0))), 1e-4f)
        assertEquals(-30f, HeadPose.yawDegrees(HeadPose.rowsFromColumnMajor(turned(30.0))), 1e-4f)
        assertEquals(ScanView.LEFT, ScanView.forYaw(HeadPose.yawDegrees(HeadPose.rowsFromColumnMajor(turned(-80.0)))))
    }
}
