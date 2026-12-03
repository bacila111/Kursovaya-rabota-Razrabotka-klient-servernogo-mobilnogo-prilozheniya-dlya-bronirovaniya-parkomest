package ru.parkly.shared

import kotlinx.serialization.Serializable

@Serializable data class RegisterRequest(val name: String, val email: String, val password: String)
@Serializable data class LoginRequest(val email: String, val password: String)
@Serializable data class UserDto(val id: Long, val name: String, val email: String)
@Serializable data class AuthResponse(val token: String, val user: UserDto)
@Serializable data class ApiError(val message: String)
@Serializable data class ParkingDto(
    val id: Long, val name: String, val address: String, val description: String,
    val hourlyRate: Int, val totalSpaces: Int, val availableSpaces: Int,
)
@Serializable data class SpaceDto(val id: Long, val number: String, val available: Boolean)
@Serializable data class BookingRequest(val spaceId: Long, val startsAt: String, val endsAt: String)
@Serializable data class BookingDto(
    val id: Long, val parkingName: String, val address: String, val spaceNumber: String,
    val startsAt: String, val endsAt: String, val totalPrice: Int, val status: String,
    val canCancel: Boolean,
)
