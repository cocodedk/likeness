package com.cocode.likeness

import java.io.OutputStream
import java.util.zip.ZipEntry
import java.util.zip.ZipOutputStream

/** Writes the scan zip: scan.json and one JPEG per view, named as scan.json says. */
object ScanZip {
    fun write(out: OutputStream, json: String, jpegs: Map<ScanView, ByteArray>) {
        ZipOutputStream(out).use { zip ->
            zip.putNextEntry(ZipEntry(Constants.SCAN_JSON_NAME))
            zip.write(json.toByteArray(Charsets.UTF_8))
            zip.closeEntry()
            for ((view, jpeg) in jpegs) {
                zip.putNextEntry(ZipEntry(view.imageName))
                zip.write(jpeg)
                zip.closeEntry()
            }
        }
    }
}
