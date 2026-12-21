package com.cocode.likeness

import kotlin.math.max
import kotlin.math.tan

/** A camera's lens focal length and sensor size, in mm, as Camera2 reports them. */
data class Lens(val focalMm: Float, val sensorWidthMm: Float, val sensorHeightMm: Float)

/** Pinhole intrinsics in pixels of the saved JPEG. */
data class Intrinsics(val fx: Double, val fy: Double, val cx: Double, val cy: Double) {
    companion object {
        /**
         * From the lens focal length and the sensor's physical size, both in mm. The frame covers the whole
         * sensor (4:3), so the long sides match whichever way the photo is turned.
         */
        fun fromFocalLength(focalMm: Float, sensorWidthMm: Float, sensorHeightMm: Float, width: Int, height: Int): Intrinsics {
            val f = focalMm * max(width, height) / max(sensorWidthMm, sensorHeightMm).toDouble()
            return Intrinsics(f, f, width / 2.0, height / 2.0)
        }

        /** The scan format's fallback: fx = fy from a vertical field of view, centre at the middle. */
        fun fromVerticalFov(width: Int, height: Int, fovDegrees: Double = Constants.FALLBACK_VERTICAL_FOV_DEGREES): Intrinsics {
            val f = height / 2.0 / tan(Math.toRadians(fovDegrees) / 2.0)
            return Intrinsics(f, f, width / 2.0, height / 2.0)
        }
    }
}
