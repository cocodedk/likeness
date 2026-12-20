package com.cocode.likeness

import android.content.Context
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.Path
import android.graphics.RectF
import android.util.AttributeSet
import android.view.View

/** The face oval: dims the preview around it, strokes it in the moment's colour, and fills it briefly on a view taken. */
class FaceFrame(context: Context, attrs: AttributeSet?) : View(context, attrs) {
    private val density = resources.displayMetrics.density
    private val oval = RectF()
    private val outside = Path()
    private val scrim = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = context.getColor(R.color.scrim) }
    private val flashFill = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = context.getColor(R.color.flash) }
    private val stroke = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        strokeWidth = Constants.OVAL_STROKE_DP * density
    }
    private var flashing = false
    private val endFlash = Runnable { flashing = false; invalidate() }

    var colour: Int = 0
        set(value) {
            if (field == value) return
            field = value
            invalidate()
        }

    /** Fills the oval for [Constants.FLASH_MS], seen even with the head turned to a profile. */
    fun flash() {
        flashing = true
        invalidate()
        removeCallbacks(endFlash)
        postDelayed(endFlash, Constants.FLASH_MS)
    }

    override fun onSizeChanged(w: Int, h: Int, oldw: Int, oldh: Int) {
        val inset = Constants.OVAL_INSET_DP * density
        val height = minOf(h - 2 * inset, (w - 2 * inset) / Constants.OVAL_WIDTH_PER_HEIGHT)
        val width = height * Constants.OVAL_WIDTH_PER_HEIGHT
        oval.set((w - width) / 2, (h - height) / 2, (w + width) / 2, (h + height) / 2)
        outside.reset()
        outside.fillType = Path.FillType.INVERSE_EVEN_ODD
        outside.addOval(oval, Path.Direction.CW)
    }

    override fun onDraw(canvas: Canvas) {
        canvas.drawPath(outside, scrim)
        if (flashing) canvas.drawOval(oval, flashFill)
        stroke.color = colour
        canvas.drawOval(oval, stroke)
    }
}
