package com.cocode.likeness

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ScanViewTest {
    @Test fun straightIsFront() {
        assertEquals(ScanView.FRONT, ScanView.forYaw(0f))
        assertEquals(ScanView.FRONT, ScanView.forYaw(Constants.FRONT_MAX_YAW))
        assertEquals(ScanView.FRONT, ScanView.forYaw(-Constants.FRONT_MAX_YAW))
    }

    @Test fun leftCheekTowardCameraIsLeft() {
        assertEquals(ScanView.LEFT, ScanView.forYaw(Constants.PROFILE_MIN_YAW))
        assertEquals(ScanView.LEFT, ScanView.forYaw(85f))
        assertEquals(ScanView.RIGHT, ScanView.forYaw(-85f))
    }

    @Test fun halfwayIsThreeQuarter() {
        assertEquals(ScanView.THREE_QUARTER_LEFT, ScanView.forYaw(30f))
        assertEquals(ScanView.THREE_QUARTER_RIGHT, ScanView.forYaw(-30f))
        assertEquals(ScanView.THREE_QUARTER_RIGHT, ScanView.forYaw(-Constants.THREE_QUARTER_MIN_YAW))
    }

    @Test fun betweenBandsIsNoView() {
        assertNull(ScanView.forYaw(15f))
        assertNull(ScanView.forYaw(-40f))
    }

    @Test fun guideAsksOnlyRequiredViews() {
        assertEquals(ScanView.FRONT, ScanView.next(emptySet()))
        assertEquals(ScanView.RIGHT, ScanView.next(setOf(ScanView.FRONT, ScanView.LEFT)))
        assertNull(ScanView.next(setOf(ScanView.FRONT, ScanView.LEFT, ScanView.RIGHT)))
        assertEquals(3, ScanView.REQUIRED_COUNT)
    }

    @Test fun completeNeedsOnlyRequiredViews() {
        assertFalse(ScanView.complete(setOf(ScanView.FRONT, ScanView.LEFT, ScanView.THREE_QUARTER_RIGHT)))
        assertTrue(ScanView.complete(setOf(ScanView.FRONT, ScanView.LEFT, ScanView.RIGHT)))
    }
}
