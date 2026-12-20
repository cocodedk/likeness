package com.cocode.likeness

import com.cocode.likeness.Constants.FRONT_MAX_YAW
import com.cocode.likeness.Constants.PROFILE_MIN_YAW
import com.cocode.likeness.Constants.THREE_QUARTER_MAX_YAW
import com.cocode.likeness.Constants.THREE_QUARTER_MIN_YAW

/** The views a scan holds, in the order the guide asks for them. [jsonName] is the name in scan.json. */
enum class ScanView(val jsonName: String, val required: Boolean) {
    FRONT("front", true),
    LEFT("left", true),
    RIGHT("right", true),
    THREE_QUARTER_LEFT("three_quarter_left", false),
    THREE_QUARTER_RIGHT("three_quarter_right", false);

    val imageName: String get() = jsonName + Constants.IMAGE_EXTENSION

    /** The head yaws (degrees, positive: the subject's left cheek toward the camera) that count as this view. */
    val band: ClosedFloatingPointRange<Float>
        get() = when (this) {
            FRONT -> -FRONT_MAX_YAW..FRONT_MAX_YAW
            LEFT -> PROFILE_MIN_YAW..Float.MAX_VALUE
            RIGHT -> -Float.MAX_VALUE..-PROFILE_MIN_YAW
            THREE_QUARTER_LEFT -> THREE_QUARTER_MIN_YAW..THREE_QUARTER_MAX_YAW
            THREE_QUARTER_RIGHT -> -THREE_QUARTER_MAX_YAW..-THREE_QUARTER_MIN_YAW
        }

    companion object {
        /** How many views a scan needs before it can be saved. */
        val REQUIRED_COUNT = entries.count { it.required }

        /** The view a head yaw counts as, or null between bands. */
        fun forYaw(yawDegrees: Float): ScanView? = entries.firstOrNull { yawDegrees in it.band }

        /** The next view the guide asks for: the first required one not yet [done], or null when all are. */
        fun next(done: Set<ScanView>): ScanView? = entries.firstOrNull { it.required && it !in done }

        /** True when every required view is [done], so the scan can be saved. */
        fun complete(done: Set<ScanView>): Boolean = next(done) == null
    }
}
