package com.cocode.likeness

/** What scan.json says about one view (docs/scan-format.md). [landmarks] are x, y, z triples. */
data class ViewRecord(
    val width: Int,
    val height: Int,
    val intrinsics: Intrinsics,
    val landmarks: List<FloatArray>,
    val pose: List<FloatArray>,
    val yawDegrees: Float,
)

/** Writes scan.json. Hand-written so the format stays exactly as documented, with no JSON library. */
object ScanJson {
    fun write(camera: String, views: Map<ScanView, ViewRecord>): String {
        val viewsJson = ScanView.entries.filter { it in views }.joinToString(",\n") { view ->
            "    \"${view.jsonName}\": ${viewJson(view, views.getValue(view))}"
        }
        return "{\n" +
            "  \"format\": ${Constants.SCAN_FORMAT_VERSION},\n" +
            "  \"camera\": \"$camera\",\n" +
            "  \"views\": {\n$viewsJson\n  }\n" +
            "}\n"
    }

    private fun viewJson(view: ScanView, r: ViewRecord): String {
        val i = r.intrinsics
        return "{" +
            "\"image\": \"${view.imageName}\", " +
            "\"width\": ${r.width}, \"height\": ${r.height}, " +
            "\"intrinsics\": {\"fx\": ${num(i.fx)}, \"fy\": ${num(i.fy)}, \"cx\": ${num(i.cx)}, \"cy\": ${num(i.cy)}}, " +
            "\"landmarks\": ${rows(r.landmarks)}, " +
            "\"pose\": ${rows(r.pose)}, " +
            "\"yaw_degrees\": ${num(r.yawDegrees)}" +
            "}"
    }

    private fun rows(rows: List<FloatArray>): String =
        rows.joinToString(",", "[", "]") { row -> row.joinToString(",", "[", "]") { num(it) } }

    // Floats print in their own shortest form: widening to Double first would print 0.01f as 0.009999999776482582.
    private fun num(value: Float): String {
        require(value.isFinite()) { "scan.json cannot hold $value" }
        return value.toString()
    }

    private fun num(value: Double): String {
        require(value.isFinite()) { "scan.json cannot hold $value" }
        return value.toString()
    }
}
