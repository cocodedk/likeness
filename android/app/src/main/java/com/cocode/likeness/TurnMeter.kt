package com.cocode.likeness

import android.content.Context
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.RectF
import android.util.AttributeSet
import android.view.View

/**
 * A bar of head turns: a band for each view (taken, asked for now, or still to take) and a marker for the
 * head's turn now. Drawn the way the nose moves on screen, so "move the marker into the band" holds for both cameras.
 */
class TurnMeter(context: Context, attrs: AttributeSet?) : View(context, attrs) {
    private val density = resources.displayMetrics.density
    private val paint = Paint(Paint.ANTI_ALIAS_FLAG)
    private val box = RectF()
    private var yaw: Float? = null
    private var sign = 1
    private var done: Set<ScanView> = emptySet()
    private var target: ScanView? = null

    fun show(yaw: Float?, front: Boolean, done: Set<ScanView>, target: ScanView?) {
        this.yaw = yaw
        sign = Guide.screenSign(front)
        this.done = done
        this.target = target
        invalidate()
    }

    override fun onDraw(canvas: Canvas) {
        bar(canvas, -Constants.METER_RANGE_DEG, Constants.METER_RANGE_DEG, Constants.METER_TRACK_DP, R.color.meter_track)
        for (view in ScanView.entries) {
            bar(canvas, view.band.start, view.band.endInclusive, Constants.METER_BAND_DP, bandColour(view))
        }
        val now = yaw ?: return
        val outline = Constants.METER_OUTLINE_DP * density
        // Kept inside the view, outline included, so a full profile turn does not clip the marker.
        val half = Constants.METER_MARKER_DP * density / 2 + outline / 2
        val x = xOf(now).coerceIn(half, width - half)
        box.set(x - half + outline / 2, outline / 2, x + half - outline / 2, height - outline / 2)
        paint.style = Paint.Style.FILL
        paint.color = context.getColor(R.color.meter_marker)
        canvas.drawRect(box, paint)
        paint.style = Paint.Style.STROKE
        paint.strokeWidth = outline
        paint.color = context.getColor(R.color.meter_outline)
        canvas.drawRect(box, paint)
    }

    private fun bandColour(view: ScanView): Int = when {
        view in done -> R.color.done_fill
        view == target -> if (yaw?.let { it in view.band } == true) R.color.state_taking else R.color.state_turning
        view.required -> R.color.band_todo
        else -> R.color.band_optional
    }

    /** Draws a rounded bar from yaw [from] to [to], [tallDp] high, centred on the meter's middle. */
    private fun bar(canvas: Canvas, from: Float, to: Float, tallDp: Float, colour: Int) {
        val a = xOf(from)
        val b = xOf(to)
        val half = tallDp * density / 2
        val mid = height / 2f
        box.set(minOf(a, b), mid - half, maxOf(a, b), mid + half)
        paint.style = Paint.Style.FILL
        paint.color = context.getColor(colour)
        canvas.drawRoundRect(box, half, half, paint)
    }

    /** The screen x of a yaw, clamped to the meter's range and flipped to the camera's screen direction. */
    private fun xOf(yawDegrees: Float): Float {
        val range = Constants.METER_RANGE_DEG
        val onScreen = (yawDegrees * sign).coerceIn(-range, range)
        return width * (onScreen + range) / (2 * range)
    }
}
