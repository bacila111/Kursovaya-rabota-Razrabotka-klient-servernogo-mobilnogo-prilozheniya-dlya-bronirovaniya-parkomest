package ru.parkly.android

import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.PathFillType
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.graphics.vector.path
import androidx.compose.ui.unit.dp

private fun eye(hidden: Boolean) = ImageVector.Builder("PasswordVisibility", 24.dp, 24.dp, 24f, 24f).apply {
    path(fill = SolidColor(Color.Black), pathFillType = PathFillType.EvenOdd) {
        moveTo(2f, 12f); curveTo(6f, 4f, 18f, 4f, 22f, 12f)
        curveTo(18f, 20f, 6f, 20f, 2f, 12f); close()
        moveTo(5f, 12f); curveTo(8f, 7f, 16f, 7f, 19f, 12f)
        curveTo(16f, 17f, 8f, 17f, 5f, 12f); close()
        moveTo(9.5f, 12f); curveTo(9.5f, 8.7f, 14.5f, 8.7f, 14.5f, 12f)
        curveTo(14.5f, 15.3f, 9.5f, 15.3f, 9.5f, 12f); close()
    }
    if (hidden) path(fill = SolidColor(Color.Black)) {
        moveTo(3f, 2f); lineTo(22f, 21f); lineTo(20f, 23f); lineTo(1f, 4f); close()
    }
}.build()
val EyeIcon = eye(false)
val EyeOffIcon = eye(true)
