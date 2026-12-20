package com.cocode.likeness

/** The colour of the moment, painted on the screen edge, the oval and the hint so it reads at a glance. */
enum class Tone { NO_FACE, TURNING, TAKING }

/** How a progress chip looks: still to take, the one asked for now, or taken. */
enum class ChipLook { TODO, NEXT, DONE }

/**
 * What the screen shows for one frame. [arrow] is the way to turn as the nose moves on screen: +1 right,
 * -1 left, 0 none. The preview is mirrored for the front camera only, so screen direction flips with it.
 */
data class Guide(
    val target: ScanView?,
    val step: Int,
    val instruction: Int,
    val hint: Int,
    val tone: Tone,
    val arrow: Int,
) {
    companion object {
        /** Derives the screen from the views [done], the head [yaw] (null: no face) and the camera in use. */
        fun of(done: Set<ScanView>, yaw: Float?, front: Boolean, denied: Boolean = false): Guide {
            val target = ScanView.next(done)
            val step = minOf(done.count { it.required } + 1, ScanView.REQUIRED_COUNT)
            val instruction = when {
                denied -> R.string.do_camera
                target == null -> R.string.do_done
                else -> instructionFor(target)
            }
            return Guide(target, step, instruction, hint(target, yaw, denied), tone(done, yaw), arrow(target, yaw, front))
        }

        /** The camera's screen direction: +1 when a left-cheek turn moves the nose to the screen's right. */
        fun screenSign(front: Boolean) = if (front) 1 else -1

        private fun instructionFor(view: ScanView) = when (view) {
            ScanView.FRONT -> R.string.do_front
            ScanView.LEFT -> R.string.do_left
            else -> R.string.do_right
        }

        private fun hint(target: ScanView?, yaw: Float?, denied: Boolean): Int = when {
            denied -> R.string.camera_denied
            target == null -> R.string.hint_done
            yaw == null -> R.string.hint_no_face
            yaw in target.band -> R.string.hint_hold
            target == ScanView.FRONT -> R.string.hint_back
            yaw * Math.signum(target.band.start) < -Constants.FRONT_MAX_YAW -> R.string.hint_other_way
            else -> R.string.hint_more
        }

        private fun tone(done: Set<ScanView>, yaw: Float?): Tone = when {
            yaw == null -> Tone.NO_FACE
            ScanView.forYaw(yaw)?.let { it !in done } == true -> Tone.TAKING
            else -> Tone.TURNING
        }

        private fun arrow(target: ScanView?, yaw: Float?, front: Boolean): Int {
            if (target == null || yaw == null) return 0
            val way = when {
                yaw < target.band.start -> 1
                yaw > target.band.endInclusive -> -1
                else -> 0
            }
            return way * screenSign(front)
        }
    }
}
