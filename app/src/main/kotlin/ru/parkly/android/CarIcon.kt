package ru.parkly.android

import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.PathFillType
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.graphics.vector.path
import androidx.compose.ui.unit.dp

/** Small project-native icon; avoids shipping the full extended Material icon library. */
val CarIcon: ImageVector = ImageVector.Builder("Car", 24.dp, 24.dp, 24f, 24f).apply {
    path(fill = SolidColor(Color.Black), pathFillType = PathFillType.EvenOdd) {
        moveTo(6f, 3f); lineTo(18f, 3f); lineTo(21f, 10f); lineTo(21f, 20f)
        lineTo(18f, 20f); lineTo(18f, 18f); lineTo(6f, 18f); lineTo(6f, 20f)
        lineTo(3f, 20f); lineTo(3f, 10f); close()
        moveTo(7.5f, 5f); lineTo(16.5f, 5f); lineTo(18.5f, 10f); lineTo(5.5f, 10f); close()
        moveTo(5f, 13f); lineTo(8f, 13f); lineTo(8f, 15f); lineTo(5f, 15f); close()
        moveTo(16f, 13f); lineTo(19f, 13f); lineTo(19f, 15f); lineTo(16f, 15f); close()
    }
}.build()
