package com.cocode.likeness

import android.graphics.Bitmap

/** One kept frame: the upright photo, what scan.json says about it, and how sharp it is. */
class Capture(val view: ScanView, val record: ViewRecord, val bitmap: Bitmap, val sharpness: Double)

/** The sharpest frame per view so far; fed from the landmarker's thread, read from the UI. */
class CaptureStore {
    private val best = mutableMapOf<ScanView, Capture>()

    /** Keeps [capture] if it is the first or the sharpest of its view. */
    @Synchronized
    fun offer(capture: Capture) {
        val kept = best[capture.view]
        if (kept == null || capture.sharpness > kept.sharpness) best[capture.view] = capture
    }

    @Synchronized
    fun done(): Set<ScanView> = best.keys.toSet()

    @Synchronized
    fun all(): List<Capture> = best.values.toList()

    @Synchronized
    fun clear() = best.clear()
}
