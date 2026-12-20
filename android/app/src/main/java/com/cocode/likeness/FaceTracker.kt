package com.cocode.likeness

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Matrix
import android.os.SystemClock
import androidx.camera.core.ImageAnalysis
import androidx.camera.core.ImageProxy
import com.google.mediapipe.framework.image.BitmapExtractor
import com.google.mediapipe.framework.image.BitmapImageBuilder
import com.google.mediapipe.framework.image.MPImage
import com.google.mediapipe.tasks.components.containers.NormalizedLandmark
import com.google.mediapipe.tasks.core.BaseOptions
import com.google.mediapipe.tasks.vision.core.RunningMode
import com.google.mediapipe.tasks.vision.facelandmarker.FaceLandmarker
import com.google.mediapipe.tasks.vision.facelandmarker.FaceLandmarkerResult
import kotlin.math.max

/**
 * Turns each camera frame upright, runs MediaPipe Face Landmarker on it in live-stream mode, and reports the
 * head yaw (null: no face) and, when the yaw falls in a view's band, a [Capture] of that frame.
 */
class FaceTracker(context: Context, private val onFrame: (yaw: Float?, capture: Capture?) -> Unit) :
    ImageAnalysis.Analyzer, AutoCloseable {

    /** The current camera's lens, for intrinsics; null falls back to the format's field-of-view estimate. */
    @Volatile
    var lens: Lens? = null

    private val landmarker = FaceLandmarker.createFromOptions(
        context,
        FaceLandmarker.FaceLandmarkerOptions.builder()
            .setBaseOptions(BaseOptions.builder().setModelAssetPath(BuildConfig.FACE_MODEL_ASSET).build())
            .setRunningMode(RunningMode.LIVE_STREAM)
            .setNumFaces(1)
            .setOutputFacialTransformationMatrixes(true)
            .setResultListener(::onResult)
            .build(),
    )
    private var lastTimestamp = 0L
    private var closed = false
    // Results of frames sent before this timestamp belong to a camera or scan that is gone.
    @Volatile private var since = 0L

    /** Drops results still in flight and takes the lens of the camera now bound (null if unknown). */
    @Synchronized
    fun restart(lens: Lens?) {
        this.lens = lens
        since = lastTimestamp + 1
    }

    @Synchronized
    override fun analyze(image: ImageProxy) {
        val upright = image.use { upright(it.toBitmap(), it.imageInfo.rotationDegrees) }
        if (closed) return
        // Live-stream mode needs strictly increasing timestamps, also across a camera switch.
        lastTimestamp = max(SystemClock.uptimeMillis(), lastTimestamp + 1)
        landmarker.detectAsync(BitmapImageBuilder(upright).build(), lastTimestamp)
    }

    @Synchronized
    override fun close() {
        closed = true
        landmarker.close()
    }

    private fun upright(frame: Bitmap, rotationDegrees: Int): Bitmap {
        if (rotationDegrees == 0) return frame
        val turn = Matrix().apply { postRotate(rotationDegrees.toFloat()) }
        return Bitmap.createBitmap(frame, 0, 0, frame.width, frame.height, turn, true)
    }

    private fun onResult(result: FaceLandmarkerResult, input: MPImage) {
        if (result.timestampMs() < since) return
        val face = result.faceLandmarks().firstOrNull()
        val matrix = result.facialTransformationMatrixes().orElse(null)?.firstOrNull()
        if (face == null || matrix == null) return onFrame(null, null)
        val pose = HeadPose.rowsFromColumnMajor(matrix)
        val yaw = HeadPose.yawDegrees(pose)
        val view = ScanView.forYaw(yaw) ?: return onFrame(yaw, null)
        val bitmap = BitmapExtractor.extract(input)
        val w = bitmap.width
        val h = bitmap.height
        val intrinsics = lens?.let { Intrinsics.fromFocalLength(it.focalMm, it.sensorWidthMm, it.sensorHeightMm, w, h) }
            ?: Intrinsics.fromVerticalFov(w, h)
        val record = ViewRecord(w, h, intrinsics, face.map { floatArrayOf(it.x(), it.y(), it.z()) }, pose, yaw)
        onFrame(yaw, Capture(view, record, bitmap, faceSharpness(bitmap, face)))
    }

    /** Laplacian variance over the face's bounding box, so the background does not count. */
    private fun faceSharpness(bitmap: Bitmap, face: List<NormalizedLandmark>): Double {
        val left = (face.minOf { it.x() } * bitmap.width).toInt().coerceIn(0, bitmap.width - 1)
        val right = (face.maxOf { it.x() } * bitmap.width).toInt().coerceIn(left + 1, bitmap.width)
        val top = (face.minOf { it.y() } * bitmap.height).toInt().coerceIn(0, bitmap.height - 1)
        val bottom = (face.maxOf { it.y() } * bitmap.height).toInt().coerceIn(top + 1, bitmap.height)
        val w = right - left
        val h = bottom - top
        val pixels = IntArray(w * h)
        bitmap.getPixels(pixels, 0, w, left, top, w, h)
        return Sharpness.laplacianVariance(IntArray(pixels.size) { Sharpness.grey(pixels[it]) }, w, h)
    }
}
