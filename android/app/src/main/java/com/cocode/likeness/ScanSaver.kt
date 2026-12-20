package com.cocode.likeness

import android.content.ContentValues
import android.content.Context
import android.content.Intent
import android.graphics.Bitmap
import android.net.Uri
import android.provider.MediaStore
import java.io.ByteArrayOutputStream
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/** Saves a scan zip to the phone's Downloads and builds the share sheet for it. Nothing is sent anywhere. */
object ScanSaver {
    fun save(context: Context, camera: String, captures: List<Capture>): Uri {
        val json = ScanJson.write(camera, captures.associate { it.view to it.record })
        val jpegs = captures.associate { it.view to jpeg(it.bitmap) }
        val stamp = SimpleDateFormat(Constants.SCAN_FILE_TIME_PATTERN, Locale.ROOT).format(Date())
        val values = ContentValues().apply {
            put(MediaStore.Downloads.DISPLAY_NAME, Constants.SCAN_FILE_PREFIX + stamp + Constants.ZIP_EXTENSION)
            put(MediaStore.Downloads.MIME_TYPE, Constants.ZIP_MIME)
            put(MediaStore.Downloads.IS_PENDING, 1)
        }
        val resolver = context.contentResolver
        val uri = checkNotNull(resolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values))
        checkNotNull(resolver.openOutputStream(uri)).use { ScanZip.write(it, json, jpegs) }
        values.clear()
        values.put(MediaStore.Downloads.IS_PENDING, 0)
        resolver.update(uri, values, null, null)
        return uri
    }

    fun shareIntent(uri: Uri, title: String): Intent = Intent.createChooser(
        Intent(Intent.ACTION_SEND)
            .setType(Constants.ZIP_MIME)
            .putExtra(Intent.EXTRA_STREAM, uri)
            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION),
        title,
    )

    private fun jpeg(bitmap: Bitmap): ByteArray =
        ByteArrayOutputStream().also { bitmap.compress(Bitmap.CompressFormat.JPEG, Constants.JPEG_QUALITY, it) }
            .toByteArray()
}
