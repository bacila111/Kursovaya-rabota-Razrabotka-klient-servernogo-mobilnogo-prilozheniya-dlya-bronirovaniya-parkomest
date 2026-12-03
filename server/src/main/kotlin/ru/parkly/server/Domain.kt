package ru.parkly.server

import java.time.Clock
import java.time.Duration
import java.time.Instant
import java.security.MessageDigest
import java.security.SecureRandom
import java.util.Base64
import javax.crypto.SecretKeyFactory
import javax.crypto.spec.PBEKeySpec

class Problem(val status: Int, override val message: String) : RuntimeException(message)

data class TimeSlot(val start: Instant, val end: Instant) {
    companion object {
        fun parse(from: String, to: String, clock: Clock = Clock.systemUTC()): TimeSlot {
            val start = runCatching { Instant.parse(from) }.getOrElse { throw Problem(400, "Неверное время начала") }
            val end = runCatching { Instant.parse(to) }.getOrElse { throw Problem(400, "Неверное время окончания") }
            if (start.isBefore(clock.instant())) throw Problem(400, "Начало брони должно быть в будущем")
            val minutes = Duration.between(start, end).toMinutes()
            if (start.epochSecond % 1800 != 0L || end.epochSecond % 1800 != 0L || start.nano != 0 || end.nano != 0)
                throw Problem(400, "Выберите время с шагом 30 минут")
            if (minutes !in 30..10080) throw Problem(400, "Продолжительность: от 30 минут до 7 дней")
            return TimeSlot(start, end)
        }
    }
    fun price(hourlyRate: Int): Int = Math.toIntExact(Duration.between(start, end).toMinutes() * hourlyRate / 60)
}

object Passwords {
    private const val ITERATIONS = 210_000
    fun hash(password: String): String {
        val salt = ByteArray(16).also(SecureRandom()::nextBytes)
        return "$ITERATIONS:${Base64.getEncoder().encodeToString(salt)}:${Base64.getEncoder().encodeToString(derive(password, salt, ITERATIONS))}"
    }
    fun verify(password: String, stored: String): Boolean = runCatching {
        val parts = stored.split(':')
        MessageDigest.isEqual(Base64.getDecoder().decode(parts[2]), derive(password, Base64.getDecoder().decode(parts[1]), parts[0].toInt()))
    }.getOrDefault(false)
    private fun derive(password: String, salt: ByteArray, iterations: Int): ByteArray {
        val spec = PBEKeySpec(password.toCharArray(), salt, iterations, 256)
        return try { SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).encoded } finally { spec.clearPassword() }
    }
}
