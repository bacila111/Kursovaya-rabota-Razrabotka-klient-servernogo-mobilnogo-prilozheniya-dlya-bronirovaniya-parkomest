package ru.parkly.server

import com.auth0.jwt.JWT
import com.auth0.jwt.algorithms.Algorithm
import com.zaxxer.hikari.HikariConfig
import com.zaxxer.hikari.HikariDataSource
import io.ktor.client.call.*
import io.ktor.client.plugins.contentnegotiation.*
import io.ktor.client.request.*
import io.ktor.http.*
import io.ktor.serialization.kotlinx.json.*
import io.ktor.server.testing.*
import org.flywaydb.core.Flyway
import org.junit.jupiter.api.*
import ru.parkly.shared.*
import java.time.*
import java.util.Date
import java.util.concurrent.Callable
import java.util.concurrent.CyclicBarrier
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import kotlin.test.*
import org.junit.jupiter.api.Test

@Tag("integration")
@TestInstance(TestInstance.Lifecycle.PER_CLASS)
class IntegrationTest {
    private lateinit var db: HikariDataSource
    private lateinit var store: Store
    private val clock = Clock.fixed(Instant.parse("2030-01-01T08:00:00Z"), ZoneOffset.UTC)
    private val secret = "integration-test-secret-at-least-32-characters"
    private val slot = BookingRequest(1, "2030-01-01T09:00:00Z", "2030-01-01T10:00:00Z")
    @BeforeAll fun setup() {
        val url = System.getenv("DB_TEST_URL") ?: error("Set DB_TEST_URL ending with /parkly_test")
        require(url.endsWith("/parkly_test")) { "Tests only run against a database named parkly_test" }
        db = HikariDataSource(HikariConfig().apply {
            jdbcUrl = url; username = System.getenv("DB_USER") ?: "parkly"; password = System.getenv("DB_PASSWORD")
        })
        Flyway.configure().dataSource(db).load().migrate()
        store = Store(db, clock)
    }
    @BeforeEach fun reset() {
        db.connection.use { it.createStatement().use { s -> s.execute("TRUNCATE bookings,users RESTART IDENTITY CASCADE") } }
    }
    @AfterAll fun close() { if (::db.isInitialized) db.close() }
    private fun user(email: String = "driver@example.test") = store.register(RegisterRequest("Водитель", email, "password123"))

    @Test fun `register normalizes email and hashes password`() {
        val user = user(" DRIVER@EXAMPLE.TEST ")
        assertEquals("driver@example.test", user.email)
        assertEquals(user.id, store.login(LoginRequest("DRIVER@example.test", "password123")).id)
        db.connection.use { c -> c.createStatement().use { s -> s.executeQuery("SELECT password_hash FROM users").use { rs -> rs.next(); assertNotEquals("password123", rs.getString(1)) } } }
    }
    @Test fun `duplicate email rejected`() {
        user()
        assertEquals(409, assertFailsWith<Problem> { user() }.status)
    }
    @Test fun `invalid credentials rejected`() {
        user()
        assertEquals(401, assertFailsWith<Problem> { store.login(LoginRequest("driver@example.test", "bad")) }.status)
        assertEquals(401, assertFailsWith<Problem> { store.login(LoginRequest("unknown@example.test", "bad")) }.status)
    }
    @Test fun `invalid registration rejected`() {
        assertEquals(400, assertFailsWith<Problem> { store.register(RegisterRequest("А", "bad", "short")) }.status)
    }
    @Test fun `search matches name and address and unknown query empty`() {
        val s = TimeSlot.parse(slot.startsAt, slot.endsAt, clock)
        assertEquals(1, store.parkings("покровка", s).size)
        assertEquals(1, store.parkings("Тихий", s).size)
        assertTrue(store.parkings("несуществующая парковка", s).isEmpty())
        assertTrue(store.parkings("%", s).isEmpty())
    }
    @Test fun `reservation price and availability update`() {
        val u = user()
        val b = store.book(u.id, slot)
        assertEquals(150, b.totalPrice)
        assertEquals("CONFIRMED", b.status)
        assertTrue(b.canCancel)
        assertFalse(store.spaces(1, TimeSlot.parse(slot.startsAt, slot.endsAt, clock)).first().available)
        assertEquals(11, store.parking(1, TimeSlot.parse(slot.startsAt, slot.endsAt, clock)).availableSpaces)
        assertEquals(1, store.bookings(u.id).size)
    }
    @Test fun `two concurrent reservations allow only one confirmation`() {
        val u = user()
        val barrier = CyclicBarrier(2)
        val pool = Executors.newFixedThreadPool(2)
        try {
            val tasks = (1..2).map { pool.submit(Callable {
                barrier.await(5, TimeUnit.SECONDS)
                try { store.book(u.id, slot); 201 } catch (e: Problem) { e.status }
            }) }
            assertEquals(listOf(201, 409), tasks.map { it.get(10, TimeUnit.SECONDS) }.sorted())
            assertEquals(1, store.bookings(u.id).size)
        } finally { pool.shutdownNow() }
    }
    @Test fun `adjacent intervals allowed`() {
        val u = user()
        store.book(u.id, slot)
        store.book(u.id, slot.copy(startsAt = slot.endsAt, endsAt = "2030-01-01T10:30:00Z"))
        assertEquals(2, store.bookings(u.id).size)
    }
    @Test fun `cancel releases slot and cannot cancel twice`() {
        val u = user(); val b = store.book(u.id, slot)
        assertEquals("CANCELLED", store.cancel(u.id, b.id).status)
        assertEquals(409, assertFailsWith<Problem> { store.cancel(u.id, b.id) }.status)
        assertTrue(store.spaces(1, TimeSlot.parse(slot.startsAt, slot.endsAt, clock)).first().available)
        store.book(u.id, slot)
    }
    @Test fun `other user cannot view or cancel booking`() {
        val owner = user(); val other = user("other@example.test"); val b = store.book(owner.id, slot)
        assertEquals(404, assertFailsWith<Problem> { store.booking(other.id, b.id) }.status)
        assertEquals(404, assertFailsWith<Problem> { store.cancel(other.id, b.id) }.status)
        assertEquals("CONFIRMED", store.booking(owner.id, b.id).status)
    }
    @Test fun `started booking cannot be cancelled`() {
        val u = user(); val b = store.book(u.id, slot)
        val later = Store(db, Clock.fixed(Instant.parse(slot.startsAt), ZoneOffset.UTC))
        assertEquals(409, assertFailsWith<Problem> { later.cancel(u.id, b.id) }.status)
        assertFalse(later.booking(u.id, b.id).canCancel)
    }
    @Test fun `REST authentication validation and booking lifecycle`() = testApplication {
        application { parkly(store, Tokens(secret)) }
        val client = createClient { install(ContentNegotiation) { json() } }
        assertEquals(HttpStatusCode.Unauthorized, client.get("/me").status)
        assertEquals(HttpStatusCode.BadRequest, client.post("/auth/register") { contentType(ContentType.Application.Json); setBody("invalid-json") }.status)
        val authResponse = client.post("/auth/register") { contentType(ContentType.Application.Json); setBody(RegisterRequest("Тестовый водитель", "api@example.test", "password123")) }
        assertEquals(HttpStatusCode.Created, authResponse.status)
        val auth = authResponse.body<AuthResponse>()
        assertEquals(auth.user, client.get("/me") { bearerAuth(auth.token) }.body<UserDto>())
        val bResponse = client.post("/bookings") { bearerAuth(auth.token); contentType(ContentType.Application.Json); setBody(slot) }
        assertEquals(HttpStatusCode.Created, bResponse.status)
        val b = bResponse.body<BookingDto>()
        assertEquals(HttpStatusCode.Conflict, client.post("/bookings") { bearerAuth(auth.token); contentType(ContentType.Application.Json); setBody(slot) }.status)
        assertEquals(1, client.get("/bookings/my") { bearerAuth(auth.token) }.body<List<BookingDto>>().size)
        assertEquals("CANCELLED", client.post("/bookings/${b.id}/cancel") { bearerAuth(auth.token) }.body<BookingDto>().status)
    }
    @Test fun `expired JWT rejected`() = testApplication {
        application { parkly(store, Tokens(secret)) }
        val expired = JWT.create().withIssuer("parkly").withAudience("parkly-android").withSubject("1")
            .withExpiresAt(Date.from(Instant.now().minusSeconds(60))).sign(Algorithm.HMAC256(secret))
        assertEquals(HttpStatusCode.Unauthorized, client.get("/me") { bearerAuth(expired) }.status)
    }
}
