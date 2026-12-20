package com.cocode.likeness

/** Every meaningful number and string of the scanner, defined once. */
object Constants {
    // scan.json, per docs/scan-format.md
    const val SCAN_FORMAT_VERSION = 1
    const val SCAN_JSON_NAME = "scan.json"
    const val IMAGE_EXTENSION = ".jpg"
    const val CAMERA_BACK = "back"
    const val CAMERA_FRONT = "front"
    const val POSE_SIZE = 4

    // Head yaw bands (degrees, absolute) that count as each view; between bands no view is taken.
    const val FRONT_MAX_YAW = 10f
    // Buzz lengths (ms): a view taken, and every required view taken (Save ready); felt when the screen is out of sight.
    const val BUZZ_VIEW_MS = 80L
    const val BUZZ_COMPLETE_MS = 600L
    const val THREE_QUARTER_MIN_YAW = 20f
    const val THREE_QUARTER_MAX_YAW = 35f
    const val PROFILE_MIN_YAW = 45f

    // Scan screen, read at arm's length: the turn meter's yaw range (degrees each side) and the flash on a view taken.
    const val METER_RANGE_DEG = 70f
    const val FLASH_MS = 250L
    // Scan screen sizes (dp) for the views drawn in code.
    const val BORDER_DP = 12f
    const val BORDER_FLASH_DP = 24f
    const val OVAL_STROKE_DP = 6f
    const val OVAL_INSET_DP = 24f
    const val OVAL_WIDTH_PER_HEIGHT = 0.75f
    const val METER_TRACK_DP = 16f
    const val METER_BAND_DP = 32f
    const val METER_MARKER_DP = 10f
    const val METER_OUTLINE_DP = 2f
    const val CHIP_CORNER_DP = 36f
    const val CHIP_STROKE_DP = 3f
    const val CHIP_NEXT_STROKE_DP = 5f

    // Intrinsics fallback when the camera reports no focal length.
    const val FALLBACK_VERTICAL_FOV_DEGREES = 65.0

    // Camera frames fed to the landmarker and kept as photos (4:3, the sensor's full view).
    const val ANALYSIS_WIDTH = 1920
    const val ANALYSIS_HEIGHT = 1440
    const val JPEG_QUALITY = 95

    // Saved file
    const val SCAN_FILE_PREFIX = "likeness-scan-"
    const val SCAN_FILE_TIME_PATTERN = "yyyyMMdd-HHmmss"
    const val ZIP_EXTENSION = ".zip"
    const val ZIP_MIME = "application/zip"

    // Grey value weights (ITU-R BT.601 luma).
    const val LUMA_RED = 299
    const val LUMA_GREEN = 587
    const val LUMA_BLUE = 114
    const val LUMA_DIVISOR = 1000
}
