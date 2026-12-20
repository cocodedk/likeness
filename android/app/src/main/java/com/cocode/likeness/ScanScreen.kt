package com.cocode.likeness

import android.app.Activity
import android.graphics.drawable.GradientDrawable
import android.view.View
import android.widget.Button
import android.widget.TextView

/** Shows a [Guide] on the scanner's views: the words, the colour of the moment, the meter, the chips and Save. */
class ScanScreen(private val activity: Activity) {
    private val density = activity.resources.displayMetrics.density
    private val step: TextView = activity.findViewById(R.id.step)
    private val arrow: TextView = activity.findViewById(R.id.arrow)
    private val instruction: TextView = activity.findViewById(R.id.instruction)
    private val intro: View = activity.findViewById(R.id.intro)
    private val hint: TextView = activity.findViewById(R.id.hint)
    private val meter: TurnMeter = activity.findViewById(R.id.meter)
    private val face: FaceFrame = activity.findViewById(R.id.face)
    private val borderView: View = activity.findViewById(R.id.border)
    private val border = GradientDrawable().also { borderView.background = it }
    private var borderDp = Constants.BORDER_DP
    private val endFlash = Runnable { borderDp = Constants.BORDER_DP; strokeBorder() }
    private var colour = activity.getColor(R.color.state_no_face)
    val save: Button = activity.findViewById(R.id.save)

    private val chips = mapOf(
        ScanView.FRONT to (R.id.chip_front to R.string.chip_front),
        ScanView.LEFT to (R.id.chip_left to R.string.chip_left),
        ScanView.RIGHT to (R.id.chip_right to R.string.chip_right),
        ScanView.THREE_QUARTER_LEFT to (R.id.chip_three_quarter_left to R.string.chip_three_quarter_left),
        ScanView.THREE_QUARTER_RIGHT to (R.id.chip_three_quarter_right to R.string.chip_three_quarter_right),
    )

    fun render(done: Set<ScanView>, yaw: Float?, front: Boolean, denied: Boolean, saving: Boolean) {
        val guide = Guide.of(done, yaw, front, denied)
        val complete = guide.target == null
        colour = activity.getColor(
            when (guide.tone) {
                Tone.NO_FACE -> R.color.state_no_face
                Tone.TURNING -> R.color.state_turning
                Tone.TAKING -> R.color.state_taking
            },
        )
        step.text = if (complete) activity.getString(R.string.step_done)
        else activity.getString(R.string.step_n, guide.step, ScanView.REQUIRED_COUNT)
        instruction.setText(guide.instruction)
        intro.visibility = if (done.isEmpty() && !denied) View.VISIBLE else View.GONE
        hint.setText(guide.hint)
        hint.setTextColor(
            when {
                denied -> activity.getColor(R.color.text_main)
                complete -> activity.getColor(R.color.done_fill)
                else -> colour
            },
        )
        arrow.setText(if (guide.arrow > 0) R.string.arrow_right else R.string.arrow_left)
        arrow.setTextColor(colour)
        arrow.visibility = when {
            complete || denied -> View.GONE
            guide.arrow == 0 -> View.INVISIBLE
            else -> View.VISIBLE
        }
        face.colour = colour
        strokeBorder()
        meter.visibility = if (complete) View.GONE else View.VISIBLE
        meter.show(yaw, front, done, guide.target)
        for ((view, ids) in chips) chip(activity.findViewById(ids.first), activity.getString(ids.second), look(view, done, guide))
        save.visibility = if (complete) View.VISIBLE else View.GONE
        save.isEnabled = complete && !saving
        save.setText(if (saving) R.string.saving else R.string.save)
    }

    /** Flashes the oval and thickens the border for a moment: a view was just taken. */
    fun flash() {
        face.flash()
        borderDp = Constants.BORDER_FLASH_DP
        strokeBorder()
        borderView.removeCallbacks(endFlash)
        borderView.postDelayed(endFlash, Constants.FLASH_MS)
    }

    private fun strokeBorder() = border.setStroke(px(borderDp), colour)

    private fun look(view: ScanView, done: Set<ScanView>, guide: Guide) = when (view) {
        in done -> ChipLook.DONE
        guide.target -> ChipLook.NEXT
        else -> ChipLook.TODO
    }

    private fun chip(chip: TextView, label: String, look: ChipLook) {
        val background = GradientDrawable().apply { cornerRadius = Constants.CHIP_CORNER_DP * density }
        when (look) {
            ChipLook.DONE -> background.setColor(activity.getColor(R.color.done_fill))
            ChipLook.NEXT -> background.setStroke(px(Constants.CHIP_NEXT_STROKE_DP), activity.getColor(R.color.state_turning))
            ChipLook.TODO -> background.setStroke(px(Constants.CHIP_STROKE_DP), activity.getColor(R.color.chip_todo_stroke))
        }
        chip.background = background
        chip.text = if (look == ChipLook.DONE) activity.getString(R.string.chip_done, label) else label
        chip.setTextColor(activity.getColor(if (look == ChipLook.DONE) R.color.on_done else R.color.text_main))
    }

    private fun px(dp: Float) = (dp * density).toInt()
}
