package com.cocode.likeness

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.util.zip.ZipInputStream

class ScanJsonTest {
    private val pose = List(4) { r -> FloatArray(4) { c -> if (r == c) 1f else 0f } }
    private fun record() = ViewRecord(
        width = 1440, height = 1920,
        intrinsics = Intrinsics(1500.0, 1500.0, 720.0, 960.0),
        landmarks = List(478) { floatArrayOf(0.5f, 0.25f, -0.01f) },
        pose = pose,
        yawDegrees = 2.5f,
    )

    @Test fun writesTheDocumentedShape() {
        val json = ScanJson.write(Constants.CAMERA_BACK, mapOf(ScanView.LEFT to record(), ScanView.FRONT to record()))
        assertTrue(json.contains("\"format\": 1"))
        assertTrue(json.contains("\"camera\": \"back\""))
        assertTrue(json.contains("\"image\": \"front.jpg\""))
        assertTrue(json.contains("\"image\": \"left.jpg\""))
        assertTrue(json.contains("\"width\": 1440, \"height\": 1920"))
        assertTrue(json.contains("\"intrinsics\": {\"fx\": 1500.0, \"fy\": 1500.0, \"cx\": 720.0, \"cy\": 960.0}"))
        assertTrue(json.contains("\"pose\": [[1.0,0.0,0.0,0.0],[0.0,1.0,0.0,0.0],[0.0,0.0,1.0,0.0],[0.0,0.0,0.0,1.0]]"))
        assertTrue(json.contains("\"yaw_degrees\": 2.5"))
        assertEquals(2 * 478, Regex("\\[0\\.5,0\\.25,-0\\.01]").findAll(json).count())
        assertFalse(json.contains("\"right\""))
        // Views come in guide order, whatever order they were given in.
        assertTrue(json.indexOf("\"front\"") < json.indexOf("\"left\""))
        assertBalanced(json)
    }

    @Test(expected = IllegalArgumentException::class)
    fun refusesNonFiniteNumbers() {
        ScanJson.write(Constants.CAMERA_FRONT, mapOf(ScanView.FRONT to record().copy(yawDegrees = Float.NaN)))
    }

    @Test fun zipHoldsJsonAndOneJpegPerView() {
        val out = ByteArrayOutputStream()
        val jpegs = mapOf(ScanView.FRONT to byteArrayOf(1, 2), ScanView.THREE_QUARTER_LEFT to byteArrayOf(3))
        ScanZip.write(out, "{}", jpegs)
        val names = mutableListOf<String>()
        ZipInputStream(ByteArrayInputStream(out.toByteArray())).use { zip ->
            generateSequence { zip.nextEntry }.forEach { names += it.name }
        }
        assertEquals(listOf("scan.json", "front.jpg", "three_quarter_left.jpg"), names)
    }

    @Test fun intrinsicsFallbackUsesSixtyFiveDegreeVerticalFov() {
        val i = Intrinsics.fromVerticalFov(1440, 1920)
        val expected = 960.0 / Math.tan(Math.toRadians(32.5))
        assertEquals(expected, i.fy, 1e-9)
        assertEquals(i.fx, i.fy, 0.0)
        assertEquals(720.0, i.cx, 0.0)
        assertEquals(960.0, i.cy, 0.0)
    }

    @Test fun intrinsicsFromFocalLengthMatchLongSides() {
        val i = Intrinsics.fromFocalLength(4.0f, 6.4f, 4.8f, 1440, 1920)
        assertEquals(1200.0, i.fx, 1e-3)
    }

    private fun assertBalanced(json: String) {
        var depth = 0
        for (ch in json) {
            if (ch == '{' || ch == '[') depth++
            if (ch == '}' || ch == ']') depth--
            assertTrue(depth >= 0)
        }
        assertEquals(0, depth)
    }
}
