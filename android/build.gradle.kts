plugins {
    alias(libs.plugins.android.application) apply false
}

tasks.register("buildSmoke") {
    group = "verification"
    description = "Build the debug APK, run the unit tests and lint."
    dependsOn(":app:assembleDebug", ":app:testDebugUnitTest", ":app:lintDebug")
}
