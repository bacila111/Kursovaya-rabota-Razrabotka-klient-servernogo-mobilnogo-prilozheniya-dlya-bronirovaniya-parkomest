package ru.parkly.android

import io.ktor.client.*
import io.ktor.client.call.*
import io.ktor.client.engine.okhttp.*
import io.ktor.client.plugins.*
import io.ktor.client.plugins.contentnegotiation.*
import io.ktor.client.request.*
import io.ktor.client.statement.*
import io.ktor.http.*
import io.ktor.serialization.kotlinx.json.*
import kotlinx.serialization.json.Json
import ru.parkly.shared.*

class ApiException(val code: Int, message: String) : Exception(message)

class Api {
    var token: String? = null
    @PublishedApi internal val client = HttpClient(OkHttp) {
        install(ContentNegotiation) { json(Json { ignoreUnknownKeys = true }) }
        install(HttpTimeout) { requestTimeoutMillis = 15_000; connectTimeoutMillis = 10_000 }
        defaultRequest { url(BuildConfig.API_BASE_URL.trimEnd('/') + "/"); contentType(ContentType.Application.Json) }
    }
    private suspend inline fun <reified T> request(path: String, method: HttpMethod = HttpMethod.Get, body: Any? = null): T {
        val response = client.request(path) {
            this.method = method
            token?.let { bearerAuth(it) }
            when (body) {
                is RegisterRequest -> setBody(body)
                is LoginRequest -> setBody(body)
                is BookingRequest -> setBody(body)
            }
        }
        if (!response.status.isSuccess()) {
            val error = runCatching { response.body<ApiError>().message }.getOrDefault("Сервер недоступен. Повторите позже")
            throw ApiException(response.status.value, error)
        }
        return response.body()
    }
    suspend fun login(email: String, password: String): AuthResponse = request("auth/login", HttpMethod.Post, LoginRequest(email, password))
    suspend fun register(name: String, email: String, password: String): AuthResponse = request("auth/register", HttpMethod.Post, RegisterRequest(name, email, password))
    private fun interval(from: String, to: String) = "from=${from.encodeURLParameter()}&to=${to.encodeURLParameter()}"
    suspend fun parkings(q: String, from: String, to: String): List<ParkingDto> = request("parking-lots?query=${q.encodeURLParameter()}&${interval(from, to)}")
    suspend fun spaces(id: Long, from: String, to: String): List<SpaceDto> = request("parking-lots/$id/spaces?${interval(from, to)}")
    suspend fun book(space: Long, from: String, to: String): BookingDto = request("bookings", HttpMethod.Post, BookingRequest(space, from, to))
    suspend fun bookings(): List<BookingDto> = request("bookings/my")
    suspend fun cancel(id: Long): BookingDto = request("bookings/$id/cancel", HttpMethod.Post)
    fun close() = client.close()
}
