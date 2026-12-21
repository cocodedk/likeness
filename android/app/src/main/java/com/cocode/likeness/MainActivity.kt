package com.cocode.likeness

import android.Manifest
import android.content.pm.PackageManager
import android.hardware.camera2.CameraCharacteristics
import android.os.Bundle
import android.os.VibrationEffect
import android.os.Vibrator
import android.util.Size
import android.widget.Button
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.result.contract.ActivityResultContracts
import androidx.annotation.OptIn
import androidx.camera.camera2.interop.Camera2CameraInfo
import androidx.camera.camera2.interop.ExperimentalCamera2Interop
import androidx.camera.core.CameraInfo
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageAnalysis
import androidx.camera.core.Preview
import androidx.camera.core.resolutionselector.AspectRatioStrategy
import androidx.camera.core.resolutionselector.ResolutionSelector
import androidx.camera.core.resolutionselector.ResolutionStrategy
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import java.util.concurrent.ExecutorService
import java.util.concurrent.Executors
import kotlin.concurrent.thread

/** The scanner: camera, face tracking, buzzes and saving; [ScanScreen] shows the guide to the next view. */
class MainActivity : ComponentActivity() {
    private val store = CaptureStore()
    private val analysisExecutor: ExecutorService = Executors.newSingleThreadExecutor()
    private var tracker: FaceTracker? = null
    // Counts camera binds; a result from an older bind's tracker is dropped on the UI thread.
    private var generation = 0
    private lateinit var screen: ScanScreen
    private var useFront = false
    private var saving = false
    private var denied = false

    private val askCamera = registerForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        denied = !granted
        if (granted) bindCamera() else render(null)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        screen = ScanScreen(this)
        findViewById<Button>(R.id.switch_camera).setOnClickListener {
            useFront = !useFront
            bindCamera()
        }
        findViewById<Button>(R.id.reset).setOnClickListener { store.clear(); render(null) }
        screen.save.setOnClickListener { saveScan() }
        render(null)
        if (checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) bindCamera()
        else askCamera.launch(Manifest.permission.CAMERA)
    }

    override fun onDestroy() {
        super.onDestroy()
        analysisExecutor.shutdown()
        tracker?.close()
    }

    private fun bindCamera() {
        val future = ProcessCameraProvider.getInstance(this)
        future.addListener({
            if (isDestroyed) return@addListener
            val provider = future.get()
            val frames = ResolutionSelector.Builder()
                .setAspectRatioStrategy(AspectRatioStrategy.RATIO_4_3_FALLBACK_AUTO_STRATEGY)
                .setResolutionStrategy(
                    ResolutionStrategy(
                        Size(Constants.ANALYSIS_WIDTH, Constants.ANALYSIS_HEIGHT),
                        ResolutionStrategy.FALLBACK_RULE_CLOSEST_LOWER_THEN_HIGHER,
                    ),
                )
                .build()
            val preview = Preview.Builder().setResolutionSelector(frames).build()
            preview.surfaceProvider = findViewById<PreviewView>(R.id.preview).surfaceProvider
            val analysis = ImageAnalysis.Builder()
                .setResolutionSelector(frames)
                .setOutputImageFormat(ImageAnalysis.OUTPUT_IMAGE_FORMAT_RGBA_8888)
                .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST)
                .build()
            // A phone with one camera only keeps that one, whichever was asked for.
            if (!provider.hasCamera(selectorFor(useFront))) useFront = !useFront
            val selector = selectorFor(useFront)
            val lens = selector.filter(provider.availableCameraInfos).firstOrNull()?.let(::lensOf)
            val bound = ++generation
            tracker?.close()
            val next = FaceTracker(this, lens) { yaw, capture ->
                runOnUiThread {
                    if (bound != generation) return@runOnUiThread
                    val before = store.done()
                    capture?.let(store::offer)
                    feedback(before, store.done())
                    render(yaw)
                }
            }
            tracker = next
            boundFront = useFront
            store.clear()
            analysis.setAnalyzer(analysisExecutor, next)
            provider.unbindAll()
            provider.bindToLifecycle(this, selector, preview, analysis)
            render(null)
        }, mainExecutor)
    }

    private fun selectorFor(front: Boolean) =
        if (front) CameraSelector.DEFAULT_FRONT_CAMERA else CameraSelector.DEFAULT_BACK_CAMERA

    // The camera the stored views were taken with: Switch camera changes useFront before the new bind clears them.
    private var boundFront = false

    // Camera2CameraInfo is deprecated in CameraX 1.7 for extension properties not yet in the artifacts used here.
    @Suppress("DEPRECATION")
    @OptIn(ExperimentalCamera2Interop::class)
    private fun lensOf(info: CameraInfo): Lens? {
        val camera2 = Camera2CameraInfo.from(info)
        val focal = camera2.getCameraCharacteristic(CameraCharacteristics.LENS_INFO_AVAILABLE_FOCAL_LENGTHS)?.firstOrNull()
        val sensor = camera2.getCameraCharacteristic(CameraCharacteristics.SENSOR_INFO_PHYSICAL_SIZE)
        return if (focal == null || sensor == null) null else Lens(focal, sensor.width, sensor.height)
    }

    // The last head turn seen, so a refresh for the Save button does not read as "no face".
    private var lastYaw: Float? = null

    private fun render(yaw: Float? = lastYaw) {
        lastYaw = yaw
        screen.render(store.done(), yaw, useFront, denied, saving)
    }

    private fun saveScan() {
        if (saving || !ScanView.complete(store.done())) return  // Start over may have emptied it since the last frame
        saving = true
        render()
        val camera = if (boundFront) Constants.CAMERA_FRONT else Constants.CAMERA_BACK
        val captures = store.all()
        thread {
            val uri = runCatching { ScanSaver.save(this, camera, captures) }.getOrNull()
            runOnUiThread {
                saving = false
                render()
                if (uri == null) return@runOnUiThread toast(R.string.save_failed)
                toast(R.string.saved)
                startActivity(ScanSaver.shareIntent(uri, getString(R.string.share_title)))
            }
        }
    }

    /** Tells by touch and a flash what the screen shows, for the profile turns where the screen is hard to read. */
    private fun feedback(before: Set<ScanView>, after: Set<ScanView>) {
        val ms = when {
            ScanView.complete(after) && !ScanView.complete(before) -> Constants.BUZZ_COMPLETE_MS
            after.size > before.size -> Constants.BUZZ_VIEW_MS
            else -> return
        }
        screen.flash()
        getSystemService(Vibrator::class.java)
            ?.vibrate(VibrationEffect.createOneShot(ms, VibrationEffect.DEFAULT_AMPLITUDE))
    }

    private fun toast(text: Int) = Toast.makeText(this, text, Toast.LENGTH_SHORT).show()
}
