package ru.parkly.server

import com.auth0.jwt.JWT
import com.auth0.jwt.algorithms.Algorithm
import io.ktor.http.*
import io.ktor.serialization.kotlinx.json.*
import io.ktor.server.application.*
import io.ktor.server.auth.*
import io.ktor.server.auth.jwt.*
import io.ktor.server.engine.*
import io.ktor.server.netty.*
import io.ktor.server.plugins.*
import io.ktor.server.plugins.contentnegotiation.*
import io.ktor.server.plugins.statuspages.*
import io.ktor.server.request.*
import io.ktor.server.response.*
import io.ktor.server.routing.*
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import ru.parkly.shared.*
import java.time.Instant
import java.util.Date

class Tokens(secret: String) {
    private val algorithm = Algorithm.HMAC256(secret.also { require(it.length >= 32) { "JWT_SECRET: минимум 32 символа" } })
    val verifier = JWT.require(algorithm).withIssuer("parkly").withAudience("parkly-android").build()
    fun issue(user: UserDto): AuthResponse = AuthResponse(JWT.create().withIssuer("parkly").withAudience("parkly-android")
        .withSubject(user.id.toString()).withExpiresAt(Date.from(Instant.now().plusSeconds(86400))).sign(algorithm), user)
}

fun main() {
    val db = database()
    val secret = System.getenv("JWT_SECRET") ?: error("Установите JWT_SECRET")
    Runtime.getRuntime().addShutdownHook(Thread { db.close() })
    embeddedServer(Netty, host = "0.0.0.0", port = System.getenv("PORT")?.toInt() ?: 8080) { parkly(Store(db), Tokens(secret)) }.start(wait = true)
}

fun Application.parkly(store: Store, tokens: Tokens) {
    install(ContentNegotiation) { json() }
    install(StatusPages) {
        exception<Problem> { call, e -> call.respond(HttpStatusCode.fromValue(e.status), ApiError(e.message)) }
        exception<BadRequestException> { call, _ -> call.respond(HttpStatusCode.BadRequest, ApiError("Проверьте формат запроса")) }
        exception<Throwable> { call, e ->
            if (e is kotlinx.coroutines.CancellationException) throw e
            this@parkly.log.error("Request failed", e)
            call.respond(HttpStatusCode.InternalServerError, ApiError("Ошибка сервера. Повторите позже"))
        }
    }
    install(Authentication) {
        jwt("session") {
            verifier(tokens.verifier)
            validate { credential -> credential.payload.subject?.toLongOrNull()?.let { JWTPrincipal(credential.payload) } }
            challenge { _, _ -> call.respond(HttpStatusCode.Unauthorized, ApiError("Сессия завершена. Войдите снова")) }
        }
    }
    routing {
        get("/health") { call.respondText("ok") }
        route("/auth") {
            post("/register") { val body = call.receive<RegisterRequest>(); call.respond(HttpStatusCode.Created, io { tokens.issue(store.register(body)) }) }
            post("/login") { val body = call.receive<LoginRequest>(); call.respond(io { tokens.issue(store.login(body)) }) }
        }
        authenticate("session") {
            get("/me") { call.respond(io { store.me(call.userId()) }) }
            get("/parking-lots") {
                val slot = call.slot(); val q = call.request.queryParameters["query"].orEmpty().take(200)
                call.respond(io { store.parkings(q, slot) })
            }
            get("/parking-lots/{id}") { val slot = call.slot(); call.respond(io { store.parking(call.id(), slot) }) }
            get("/parking-lots/{id}/spaces") { val slot = call.slot(); call.respond(io { store.spaces(call.id(), slot) }) }
            post("/bookings") {
                val request = call.receive<BookingRequest>()
                call.respond(HttpStatusCode.Created, io { store.book(call.userId(), request) })
            }
            get("/bookings/my") { call.respond(io { store.bookings(call.userId()) }) }
            get("/bookings/{id}") { call.respond(io { store.booking(call.userId(), call.id()) }) }
            post("/bookings/{id}/cancel") { call.respond(io { store.cancel(call.userId(), call.id()) }) }
        }
    }
}
private suspend fun <T> io(block: () -> T): T = withContext(Dispatchers.IO) { block() }
private fun ApplicationCall.userId(): Long = principal<JWTPrincipal>()!!.subject!!.toLong()
private fun ApplicationCall.id(): Long = parameters["id"]?.toLongOrNull()?.takeIf { it > 0 } ?: throw Problem(400, "Неверный идентификатор")
private fun ApplicationCall.slot(): TimeSlot = TimeSlot.parse(request.queryParameters["from"] ?: throw Problem(400, "Укажите начало интервала"), request.queryParameters["to"] ?: throw Problem(400, "Укажите окончание интервала"))
