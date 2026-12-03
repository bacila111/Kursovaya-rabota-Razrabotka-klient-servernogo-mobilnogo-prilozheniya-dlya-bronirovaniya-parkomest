package ru.parkly.android

import androidx.test.platform.app.InstrumentationRegistry
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.runBlocking
import org.junit.Assert.*
import org.junit.Test
import ru.parkly.shared.ParkingDto

class HistoryTest {
    @Test fun historyIsBoundedPersistentUniqueAndAccountScoped() = runBlocking {
        val ctx = InstrumentationRegistry.getInstrumentation().targetContext
        val first = Preferences(ctx)
        val user = -System.currentTimeMillis()
        fun parking(id: Long) = ParkingDto(id, "Парковка $id", "Адрес", "Описание", 100, 12, 12)
        try {
            for (id in 1L..11L) first.remember(user, parking(id))
            val reloaded = Preferences(ctx)
            assertEquals((11L downTo 2L).toList(), reloaded.history(user).first().map { it.id })
            reloaded.remember(user, parking(5))
            assertEquals(5L, first.history(user).first().first().id)
            assertEquals(10, first.history(user).first().map { it.id }.distinct().size)
            assertTrue(first.history(user - 1).first().isEmpty())
            first.clearHistory(user)
            assertTrue(reloaded.history(user).first().isEmpty())
        } finally { first.clearHistory(user) }
    }
}
