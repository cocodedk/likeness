package com.cocode.likeness

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class GuideTest {
    private val none = emptySet<ScanView>()
    private val front = setOf(ScanView.FRONT)
    private val frontLeft = setOf(ScanView.FRONT, ScanView.LEFT)
    private val required = setOf(ScanView.FRONT, ScanView.LEFT, ScanView.RIGHT)

    @Test fun stepsFollowTheRequiredViews() {
        assertEquals(1, Guide.of(none, null, true).step)
        assertEquals(R.string.do_front, Guide.of(none, null, true).instruction)
        assertEquals(2, Guide.of(front + ScanView.THREE_QUARTER_LEFT, null, true).step)
        assertEquals(R.string.do_left, Guide.of(front, null, true).instruction)
        assertEquals(R.string.do_right, Guide.of(frontLeft, null, true).instruction)
        val done = Guide.of(required, 0f, true)
        assertNull(done.target)
        assertEquals(ScanView.REQUIRED_COUNT, done.step)
        assertEquals(R.string.do_done, done.instruction)
        assertEquals(R.string.hint_done, done.hint)
        assertEquals(0, done.arrow)
    }

    @Test fun eachHint() {
        assertEquals(R.string.hint_no_face, Guide.of(none, null, true).hint)
        assertEquals(R.string.hint_back, Guide.of(none, 15f, true).hint)
        assertEquals(R.string.hint_hold, Guide.of(front, 50f, true).hint)
        assertEquals(R.string.hint_more, Guide.of(front, 30f, true).hint)
        assertEquals(R.string.hint_other_way, Guide.of(front, -20f, true).hint)
        assertEquals(R.string.hint_more, Guide.of(frontLeft, -5f, true).hint)
        assertEquals(R.string.hint_other_way, Guide.of(frontLeft, 30f, true).hint)
    }

    @Test fun deniedCameraSaysSo() {
        val guide = Guide.of(none, null, true, denied = true)
        assertEquals(R.string.do_camera, guide.instruction)
        assertEquals(R.string.camera_denied, guide.hint)
    }

    @Test fun toneShowsWhetherAViewIsBeingTaken() {
        assertEquals(Tone.NO_FACE, Guide.of(none, null, true).tone)
        assertEquals(Tone.TAKING, Guide.of(front, 30f, true).tone)
        assertEquals(Tone.TURNING, Guide.of(front, 15f, true).tone)
        assertEquals(Tone.TURNING, Guide.of(front, 0f, true).tone)
    }

    @Test fun arrowFollowsTheNoseOnScreenForBothCameras() {
        assertEquals(1, Guide.of(front, 0f, true).arrow)
        assertEquals(-1, Guide.of(front, 0f, false).arrow)
        assertEquals(-1, Guide.of(frontLeft, 0f, true).arrow)
        assertEquals(1, Guide.of(frontLeft, 0f, false).arrow)
        assertEquals(-1, Guide.of(none, 20f, true).arrow)
        assertEquals(0, Guide.of(front, 50f, true).arrow)
        assertEquals(0, Guide.of(front, null, true).arrow)
    }
}
