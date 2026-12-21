package com.cocode.likeness

/** Image sharpness as the variance of the 4-neighbour Laplacian over grey values; higher is sharper. */
object Sharpness {
    fun laplacianVariance(grey: IntArray, width: Int, height: Int): Double {
        if (width < 3 || height < 3) return 0.0
        var sum = 0.0
        var sumSquares = 0.0
        var count = 0
        for (y in 1 until height - 1) {
            for (x in 1 until width - 1) {
                val i = y * width + x
                val lap = grey[i - 1] + grey[i + 1] + grey[i - width] + grey[i + width] - 4 * grey[i]
                sum += lap
                sumSquares += lap.toDouble() * lap
                count++
            }
        }
        val mean = sum / count
        return sumSquares / count - mean * mean
    }

    /** Grey value of an ARGB pixel. */
    fun grey(argb: Int): Int {
        val r = (argb shr 16) and 0xFF
        val g = (argb shr 8) and 0xFF
        val b = argb and 0xFF
        return (Constants.LUMA_RED * r + Constants.LUMA_GREEN * g + Constants.LUMA_BLUE * b) / Constants.LUMA_DIVISOR
    }
}
