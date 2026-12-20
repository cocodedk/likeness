package com.cocode.likeness

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class SharpnessTest {
    @Test fun flatImageHasNoSharpness() {
        assertEquals(0.0, Sharpness.laplacianVariance(IntArray(25) { 128 }, 5, 5), 0.0)
    }

    @Test fun edgesAreSharperThanBlur() {
        val sharp = IntArray(64) { if ((it % 8 + it / 8) % 2 == 0) 255 else 0 }
        val blurred = IntArray(64) { 100 + (it % 8) * 4 }
        assertTrue(Sharpness.laplacianVariance(sharp, 8, 8) > Sharpness.laplacianVariance(blurred, 8, 8))
    }

    @Test fun greyWeighsGreenMost() {
        assertEquals(255, Sharpness.grey(0xFFFFFFFF.toInt()))
        assertTrue(Sharpness.grey(0xFF00FF00.toInt()) > Sharpness.grey(0xFFFF0000.toInt()))
    }
}
