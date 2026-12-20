package com.cocode.likeness

import android.Manifest
import android.content.pm.PackageManager
import android.hardware.camera2.CameraCharacteristics
import android.os.Bundle
import android.os.VibrationEffect
import android.os.Vibrator
import android.util.Size
import android.widget.Button
import android.widget.TextView
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.camera2.interop.Camera2CameraInfo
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

/** The scanner screen: camera preview, the guide to the next view, and Save. */
class MainActivity : ComponentActivity() {
    private val store = CaptureStore()
    private val analysisExecutor: ExecutorService = Executors.newSingleThreadExecutor()
    private var tracker: FaceTracker? = null
    // Counts camera binds; a result from an older bind's tracker is dropped on the UI thread.
    private var generation = 0
    private lateinit var guide: TextView
    private lateinit var live: TextView
    private lateinit var status: TextView
    private lateinit var save: Button
    private var useFront = false
    private var saving = false

    private val askCamera = registerForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        if (granted) bindCamera() else guide.setText(R.string.camera_denied)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        guide = findViewById(R.id.guide)
        live = findViewById(R.id.live)
        status = findViewById(R.id.status)
        save = findViewById(R.id.save)
        findViewById<Button>(R.id.switch_camera).setOnClickListener {
            useFront = !useFront
            bindCamera()
        }
        findViewById<Button>(R.id.reset).setOnClickListener { store.clear(); render(null, null) }
        save.setOnClickListener { saveScan() }
        render(null, null)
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
            val selector = if (useFront) CameraSelector.DEFAULT_FRONT_CAMERA else CameraSelector.DEFAULT_BACK_CAMERA
            val lens = selector.filter(provider.availableCameraInfos).firstOrNull()?.let(::lensOf)
            val bound = ++generation
            tracker?.close()
            val next = FaceTracker(this, lens) { yaw, capture ->
                runOnUiThread {
                    if (bound != generation) return@runOnUiThread
                    val before = store.done()
                    capture?.let(store::offer)
                    buzz(before, store.done())
                    render(yaw, capture?.view)
                }
            }
            tracker = next
            store.clear()
            analysis.setAnalyzer(analysisExecutor, next)
            provider.unbindAll()
            provider.bindToLifecycle(this, selector, preview, analysis)
            render(null, null)
        }, mainExecutor)
    }

    // Camera2CameraInfo is deprecated in CameraX 1.7 for extension properties not yet in the artifacts used here.
    @Suppress("DEPRECATION")
    private fun lensOf(info: CameraInfo): Lens? {
        val camera2 = Camera2CameraInfo.from(info)
        val focal = camera2.getCameraCharacteristic(CameraCharacteristics.LENS_INFO_AVAILABLE_FOCAL_LENGTHS)?.firstOrNull()
        val sensor = camera2.getCameraCharacteristic(CameraCharacteristics.SENSOR_INFO_PHYSICAL_SIZE)
        return if (focal == null || sensor == null) null else Lens(focal, sensor.width, sensor.height)
    }

    private fun render(yaw: Float?, view: ScanView?) {
        val done = store.done()
        guide.text = ScanView.next(done)?.let { getString(guideText(it)) } ?: getString(R.string.guide_done)
        live.text = when {
            yaw == null -> getString(R.string.live_no_face)
            view == null -> getString(R.string.live_between, yaw)
            else -> getString(R.string.live_view, yaw, label(view))
        }
        status.text = ScanView.entries.joinToString("   ") {
            getString(if (it in done) R.string.status_done else R.string.status_todo, label(it))
        }
        save.isEnabled = !saving && ScanView.complete(done)
    }

    private fun saveScan() {
        saving = true
        save.isEnabled = false
        val camera = if (useFront) Constants.CAMERA_FRONT else Constants.CAMERA_BACK
        val captures = store.all()
        thread {
            val uri = runCatching { ScanSaver.save(this, camera, captures) }.getOrNull()
            runOnUiThread {
                saving = false
                save.isEnabled = ScanView.complete(store.done())
                if (uri == null) return@runOnUiThread toast(R.string.save_failed)
                toast(R.string.saved)
                startActivity(ScanSaver.shareIntent(uri, getString(R.string.share_title)))
            }
        }
    }

    /** Tells by touch what the screen shows, for the profile turns where the screen is out of sight. */
    private fun buzz(before: Set<ScanView>, after: Set<ScanView>) {
        val ms = when {
            ScanView.complete(after) && !ScanView.complete(before) -> Constants.BUZZ_COMPLETE_MS
            after.size > before.size -> Constants.BUZZ_VIEW_MS
            else -> return
        }
        getSystemService(Vibrator::class.java)
            ?.vibrate(VibrationEffect.createOneShot(ms, VibrationEffect.DEFAULT_AMPLITUDE))
    }

    private fun toast(text: Int) = Toast.makeText(this, text, Toast.LENGTH_SHORT).show()

    private fun label(view: ScanView) = view.jsonName.replace('_', ' ')

    private fun guideText(view: ScanView) = when (view) {
        ScanView.FRONT -> R.string.guide_front
        ScanView.LEFT -> R.string.guide_left
        ScanView.RIGHT -> R.string.guide_right
        ScanView.THREE_QUARTER_LEFT -> R.string.guide_three_quarter_left
        ScanView.THREE_QUARTER_RIGHT -> R.string.guide_three_quarter_right
    }
}
