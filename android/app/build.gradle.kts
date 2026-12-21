import java.io.File
import java.net.URI

plugins {
    alias(libs.plugins.android.application)
}

// MediaPipe Face Landmarker model (Apache 2.0), fetched into assets at build time, never committed.
val faceModelAsset = "face_landmarker.task"
val faceModelUrl =
    "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/latest/$faceModelAsset"
val faceModelFile = layout.projectDirectory.file("src/main/assets/$faceModelAsset").asFile

val downloadFaceModel by tasks.registering {
    description = "Fetches the MediaPipe Face Landmarker model into the app's assets."
    outputs.file(faceModelFile)
    onlyIf { !faceModelFile.exists() }
    doLast {
        faceModelFile.parentFile.mkdirs()
        // Fetched beside the asset and moved in whole, so a broken download never passes for the model.
        val partial = File(faceModelFile.path + ".part")
        URI(faceModelUrl).toURL().openStream().use { input ->
            partial.outputStream().use { input.copyTo(it) }
        }
        check(partial.renameTo(faceModelFile)) { "could not move $partial into place" }
    }
}
tasks.named("preBuild") { dependsOn(downloadFaceModel) }

android {
    namespace = "com.cocode.likeness"
    compileSdk = 37

    defaultConfig {
        applicationId = "com.cocode.likeness"
        // 29: MediaStore.Downloads, so saving needs no storage permission.
        minSdk = 29
        targetSdk = 36
        versionCode = 1
        versionName = "0.1.0"
        buildConfigField("String", "FACE_MODEL_ASSET", "\"$faceModelAsset\"")
    }
    buildFeatures {
        buildConfig = true
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    androidResources {
        // The model is memory-mapped by MediaPipe, so it must stay uncompressed.
        noCompress += "task"
    }
}

dependencies {
    implementation(libs.androidx.activity.ktx)
    implementation(libs.camera.camera2)
    implementation(libs.camera.lifecycle)
    implementation(libs.camera.view)
    implementation(libs.mediapipe.tasks.vision)
    implementation(libs.material)
    testImplementation(libs.junit)
}
