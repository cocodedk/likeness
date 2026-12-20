package com.cocode.likeness

import kotlin.math.abs

/** The views a scan holds, in the order the guide asks for them. [jsonName] is the name in scan.json. */
enum class ScanView(val jsonName: String, val required: Boolean) {
    FRONT("front", true),
    LEFT("left", true),
    RIGHT("right", true),
    THREE_QUARTER_LEFT("three_quarter_left", false),
    THREE_QUARTER_RIGHT("three_quarter_right", false);

    val imageName: String get() = jsonName + Constants.IMAGE_EXTENSION

    companion object {
        /** The view a head yaw counts as (positive: the subject's left cheek toward the camera), or null between bands. */
        fun forYaw(yawDegrees: Float): ScanView? {
            val turn = abs(yawDegrees)
            val toLeft = yawDegrees > 0
            return when {
                turn <= Constants.FRONT_MAX_YAW -> FRONT
                turn >= Constants.PROFILE_MIN_YAW -> if (toLeft) LEFT else RIGHT
                turn in Constants.THREE_QUARTER_MIN_YAW..Constants.THREE_QUARTER_MAX_YAW ->
                    if (toLeft) THREE_QUARTER_LEFT else THREE_QUARTER_RIGHT
                else -> null
            }
        }

        /** The next view to take: the first one in guide order not yet [done], or null when all are. */
        fun next(done: Set<ScanView>): ScanView? = entries.firstOrNull { it !in done }

        /** True when every required view is [done], so the scan can be saved. */
        fun complete(done: Set<ScanView>): Boolean = entries.filter { it.required }.all { it in done }
    }
}
