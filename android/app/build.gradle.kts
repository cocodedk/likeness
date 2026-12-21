import java.io.File
import java.net.URI

plugins {
    alias(libs.plugins.android.application)
}

// gradle.properties is the only place the version is set. The release workflow and F-Droid's checkupdates both
// read these same two lines at each tag. (Not named versionName/versionCode: defaultConfig's own would shadow them.)
val appVersionName: String = providers.gradleProperty("VERSION_NAME").get()
val appVersionCode: Int = providers.gradleProperty("VERSION_CODE").get().toInt()

val signingKeystorePath = System.getenv("KEYSTORE_PATH")?.takeIf { it.isNotBlank() }
val signingKeystorePassword = System.getenv("KEYSTORE_PASSWORD")?.takeIf { it.isNotBlank() }
val signingKeyAlias = System.getenv("KEY_ALIAS")?.takeIf { it.isNotBlank() }
val signingKeyPassword = System.getenv("KEY_PASSWORD")?.takeIf { it.isNotBlank() }
val signingKeystoreFile = signingKeystorePath?.let { rootProject.file(it).absoluteFile }?.takeIf { it.isFile }
val hasSigningConfig = signingKeystoreFile != null && signingKeystorePassword != null &&
    signingKeyAlias != null && signingKeyPassword != null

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
        versionCode = appVersionCode
        versionName = appVersionName
        buildConfigField("String", "FACE_MODEL_ASSET", "\"$faceModelAsset\"")
    }
    buildFeatures {
        buildConfig = true
    }
    if (hasSigningConfig) {
        signingConfigs {
            create("release") {
                storeFile = signingKeystoreFile!!
                storePassword = signingKeystorePassword
                keyAlias = signingKeyAlias
                keyPassword = signingKeyPassword
            }
        }
    }
    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
            if (hasSigningConfig) signingConfig = signingConfigs.getByName("release")
        }
    }
    // Otherwise AGP adds a Google-encrypted dependency list to the APK signing block, which F-Droid rejects.
    dependenciesInfo {
        includeInApk = false
        includeInBundle = false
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
