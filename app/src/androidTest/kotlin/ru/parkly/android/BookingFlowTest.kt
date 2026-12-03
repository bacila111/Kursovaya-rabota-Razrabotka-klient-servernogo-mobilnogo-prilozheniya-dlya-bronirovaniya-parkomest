package ru.parkly.android

import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.test.espresso.Espresso
import androidx.test.platform.app.InstrumentationRegistry
import android.graphics.Bitmap
import org.junit.Rule
import org.junit.Test
import java.io.File
import kotlinx.coroutines.runBlocking

/** Requires the local Ktor server reachable at the debug API_BASE_URL. */
class BookingFlowTest {
    @get:Rule val rule = createAndroidComposeRule<MainActivity>()
    private fun waitFor(text: String) = rule.waitUntil(20_000) {
        rule.onAllNodesWithText(text).fetchSemanticsNodes().isNotEmpty()
    }
    private fun screenshot(name: String) {
        rule.waitForIdle()
        if (InstrumentationRegistry.getArguments().getString("demo") == "true") Thread.sleep(1800)
        val bitmap = rule.onRoot().captureToImage().asAndroidBitmap()
        val dir = InstrumentationRegistry.getInstrumentation().targetContext.getExternalFilesDir("screenshots")!!
        dir.mkdirs()
        File(dir, "$name.png").outputStream().use { bitmap.compress(Bitmap.CompressFormat.PNG, 100, it) }
    }
    @Test fun registerSearchRotateBookCancelAndTheme() {
        runBlocking { Preferences(InstrumentationRegistry.getInstrumentation().targetContext).dark(false) }
        screenshot("00-auth")
        rule.onNodeWithText("Нет аккаунта? Зарегистрироваться").performScrollTo().performClick()
        screenshot("01-registration")
        rule.onNodeWithText("Ваше имя").performScrollTo().performTextInput("Тестовый водитель")
        rule.onNodeWithText("Электронная почта").performScrollTo().performTextInput("android-${System.currentTimeMillis()}@example.test")
        rule.onNodeWithText("Пароль").performScrollTo().performTextInput("password123")
        rule.onNodeWithText("Повторите пароль").performScrollTo().performTextInput("password123")
        Espresso.closeSoftKeyboard()
        rule.onNodeWithText("Создать аккаунт").performScrollTo().performClick()
        waitFor("Парковки в городе")
        waitFor("Тихий центр")
        screenshot("02-search")

        rule.onNodeWithText("Название или адрес парковки").performTextInput("Покровка")
        Espresso.closeSoftKeyboard()
        rule.activityRule.scenario.recreate()
        rule.onNodeWithText("Покровка").assertExists()
        rule.onNodeWithText("Найти").performClick()
        waitFor("Тихий центр")
        rule.onNodeWithText("Тихий центр").performScrollTo().performClick()
        waitFor("A-01")
        screenshot("03-spaces")
        rule.onNodeWithText("A-01").performScrollTo().performClick()
        screenshot("04-confirmation")
        rule.onNodeWithText("Забронировать место").performScrollTo().performClick()
        waitFor("Предстоящая")
        screenshot("05-booking")
        rule.onNodeWithText("Отменить бронирование").performScrollTo().performClick()
        rule.onNodeWithText("Отменить бронь").performClick()
        waitFor("Отменена")
        screenshot("06-cancelled")
        rule.onNodeWithText("Все мои брони").performScrollTo().performClick()
        waitFor("Мои брони")
        screenshot("07-bookings")
        rule.onNodeWithText("Профиль").performClick()
        screenshot("08-profile")
        rule.onNode(isToggleable()).performClick()
        rule.waitUntil(5000) { runCatching { rule.onNode(isToggleable()).assertIsOn(); true }.getOrDefault(false) }
        screenshot("09-dark-profile")
        rule.onNodeWithText("Парковки").performClick()
        waitFor("Найти")
        rule.onNodeWithContentDescription("Очистить").performScrollTo().performClick()
        rule.onNodeWithText("Название или адрес парковки").performScrollTo().performClick()
        waitFor("Недавно смотрели")
        screenshot("10-history")
        rule.onNodeWithText("Очистить историю").performScrollTo().performClick()
        rule.waitUntil(5000) { rule.onAllNodesWithText("Недавно смотрели").fetchSemanticsNodes().isEmpty() }
        Espresso.closeSoftKeyboard()
        rule.onNodeWithText("Название или адрес парковки").performScrollTo().performTextInput("Несуществующая парковка")
        rule.onNodeWithText("Найти").performScrollTo().performClick()
        waitFor("Ничего не найдено")
        screenshot("11-empty-search")
    }
}
