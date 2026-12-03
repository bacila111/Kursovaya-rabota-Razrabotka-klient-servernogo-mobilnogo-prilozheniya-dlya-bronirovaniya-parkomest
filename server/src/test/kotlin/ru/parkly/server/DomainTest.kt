package ru.parkly.server

import java.time.Clock
import java.time.Instant
import java.time.ZoneOffset
import kotlin.test.*

class DomainTest {
    private val clock = Clock.fixed(Instant.parse("2030-01-01T08:00:00Z"), ZoneOffset.UTC)
    @Test fun `valid half hour slot has correct price`() {
        assertEquals(75, TimeSlot.parse("2030-01-01T09:00:00Z", "2030-01-01T09:30:00Z", clock).price(150))
    }
    @Test fun `past start rejected`() {
        assertEquals(400, assertFailsWith<Problem> { TimeSlot.parse("2030-01-01T07:00:00Z", "2030-01-01T10:00:00Z", clock) }.status)
    }
    @Test fun `reverse interval rejected`() {
        assertFailsWith<Problem> { TimeSlot.parse("2030-01-01T10:00:00Z", "2030-01-01T09:00:00Z", clock) }
    }
    @Test fun `zero duration rejected`() {
        assertFailsWith<Problem> { TimeSlot.parse("2030-01-01T09:00:00Z", "2030-01-01T09:00:00Z", clock) }
    }
    @Test fun `non half hour start rejected`() {
        assertFailsWith<Problem> { TimeSlot.parse("2030-01-01T09:15:00Z", "2030-01-01T10:00:00Z", clock) }
    }
    @Test fun `invalid timestamp rejected`() {
        assertFailsWith<Problem> { TimeSlot.parse("no-date", "2030-01-01T10:00:00Z", clock) }
    }
    @Test fun `more than seven days rejected`() {
        assertFailsWith<Problem> { TimeSlot.parse("2030-01-01T09:00:00Z", "2030-01-09T10:00:00Z", clock) }
    }
    @Test fun `hashes are salted and password verified`() {
        val a = Passwords.hash("test-password")
        val b = Passwords.hash("test-password")
        assertNotEquals(a, b)
        assertTrue(Passwords.verify("test-password", a))
        assertFalse(Passwords.verify("wrong", a))
        assertFalse(Passwords.verify("test-password", "broken"))
    }
}
