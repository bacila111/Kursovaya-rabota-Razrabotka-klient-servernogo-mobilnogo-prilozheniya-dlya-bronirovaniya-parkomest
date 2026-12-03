package ru.parkly.server

import com.zaxxer.hikari.HikariConfig
import com.zaxxer.hikari.HikariDataSource
import org.flywaydb.core.Flyway
import ru.parkly.shared.*
import java.sql.Connection
import java.sql.PreparedStatement
import java.sql.ResultSet
import java.sql.SQLException
import java.sql.Timestamp
import java.time.Clock
import javax.sql.DataSource

fun database(): HikariDataSource {
    val config = HikariConfig().apply {
        jdbcUrl = System.getenv("DB_URL") ?: "jdbc:postgresql://localhost:55432/parkly"
        username = System.getenv("DB_USER") ?: "parkly"
        password = System.getenv("DB_PASSWORD") ?: error("Установите DB_PASSWORD")
        maximumPoolSize = 8
    }
    return HikariDataSource(config).also {
        Flyway.configure().dataSource(it).load().migrate()
    }
}

class Store(private val db: DataSource, private val clock: Clock = Clock.systemUTC()) {
    private fun PreparedStatement.bind(values: Array<out Any?>) = values.forEachIndexed { i, value -> setObject(i + 1, value) }
    private fun <T> Connection.query(sql: String, vararg args: Any?, map: (ResultSet) -> T): List<T> =
        prepareStatement(sql).use { q -> q.bind(args); q.executeQuery().use { rs -> buildList { while (rs.next()) add(map(rs)) } } }
    private fun Connection.execute(sql: String, vararg args: Any?): Int = prepareStatement(sql).use { q -> q.bind(args); q.executeUpdate() }
    private fun <T> read(block: Connection.() -> T): T = db.connection.use(block)
    private fun <T> transaction(block: Connection.() -> T): T = db.connection.use { c ->
        c.autoCommit = false
        try { block(c).also { c.commit() } } catch (e: Exception) { c.rollback(); throw e }
    }
    private fun user(rs: ResultSet) = UserDto(rs.getLong("id"), rs.getString("name"), rs.getString("email"))

    fun register(request: RegisterRequest): UserDto {
        val name = request.name.trim()
        val email = request.email.trim().lowercase()
        if (name.length !in 2..80) throw Problem(400, "Имя должно содержать от 2 до 80 символов")
        if (email.length > 254 || !Regex("^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$").matches(email)) throw Problem(400, "Укажите корректную почту")
        if (request.password.length !in 8..128) throw Problem(400, "Пароль должен содержать от 8 до 128 символов")
        val hash = Passwords.hash(request.password)
        return try { read { query("INSERT INTO users(name,email,password_hash) VALUES (?,?,?) RETURNING *", name, email, hash, map = ::user).single() } }
        catch (e: SQLException) { if (e.sqlState == "23505") throw Problem(409, "Эта почта уже зарегистрирована"); throw e }
    }
    fun login(request: LoginRequest): UserDto {
        if (request.password.length > 128) throw Problem(401, "Неверная почта или пароль")
        val row = read { query("SELECT * FROM users WHERE email=?", request.email.trim().lowercase()) { user(it) to it.getString("password_hash") }.firstOrNull() }
        if (!Passwords.verify(request.password, row?.second ?: DUMMY_HASH) || row == null) throw Problem(401, "Неверная почта или пароль")
        return row.first
    }
    fun me(id: Long): UserDto = read { query("SELECT * FROM users WHERE id=?", id, map = ::user).firstOrNull() } ?: throw Problem(401, "Войдите снова")

    fun parkings(query: String, slot: TimeSlot): List<ParkingDto> = read {
        query("""
            SELECT p.*, count(s.id)::int AS total,
            count(s.id) FILTER (WHERE NOT EXISTS (
                SELECT 1 FROM bookings b WHERE b.parking_space_id=s.id AND b.status='CONFIRMED'
                AND b.starts_at < ? AND b.ends_at > ?
            ))::int AS available
            FROM parking_lots p JOIN parking_spaces s ON s.parking_lot_id=p.id AND s.is_active
            WHERE p.is_active AND (p.name ILIKE ? ESCAPE '!' OR p.address ILIKE ? ESCAPE '!')
            GROUP BY p.id ORDER BY p.id
        """.trimIndent(), Timestamp.from(slot.end), Timestamp.from(slot.start), like(query), like(query)) {
            ParkingDto(it.getLong("id"), it.getString("name"), it.getString("address"), it.getString("description"), it.getInt("hourly_rate"), it.getInt("total"), it.getInt("available"))
        }
    }
    fun parking(id: Long, slot: TimeSlot): ParkingDto = parkings("", slot).find { it.id == id } ?: throw Problem(404, "Парковка не найдена")
    fun spaces(parkingId: Long, slot: TimeSlot): List<SpaceDto> = read {
        query("""
            SELECT s.id,s.number, NOT EXISTS (SELECT 1 FROM bookings b
                WHERE b.parking_space_id=s.id AND b.status='CONFIRMED' AND b.starts_at < ? AND b.ends_at > ?) AS available
            FROM parking_spaces s JOIN parking_lots p ON p.id=s.parking_lot_id
            WHERE p.id=? AND p.is_active AND s.is_active ORDER BY s.number
        """.trimIndent(), Timestamp.from(slot.end), Timestamp.from(slot.start), parkingId) { SpaceDto(it.getLong("id"), it.getString("number"), it.getBoolean("available")) }
    }
    fun book(userId: Long, request: BookingRequest): BookingDto {
        val slot = TimeSlot.parse(request.startsAt, request.endsAt, clock)
        val id = try { transaction {
            val rate = query("SELECT p.hourly_rate FROM parking_spaces s JOIN parking_lots p ON p.id=s.parking_lot_id WHERE s.id=? AND s.is_active AND p.is_active", request.spaceId) { it.getInt(1) }.firstOrNull() ?: throw Problem(404, "Место не найдено")
            query("INSERT INTO bookings(user_id,parking_space_id,starts_at,ends_at,total_price) VALUES (?,?,?,?,?) RETURNING id", userId, request.spaceId, Timestamp.from(slot.start), Timestamp.from(slot.end), slot.price(rate)) { it.getLong(1) }.single()
        } } catch (e: SQLException) { if (e.sqlState == "23P01") throw Problem(409, "Это место уже забронировали. Выберите другое"); throw e }
        return booking(userId, id)
    }
    private val bookingSelect = """
        SELECT b.*,p.name AS parking_name,p.address,s.number FROM bookings b
        JOIN parking_spaces s ON s.id=b.parking_space_id JOIN parking_lots p ON p.id=s.parking_lot_id
    """.trimIndent()
    private fun bookingDto(rs: ResultSet): BookingDto {
        val start = rs.getTimestamp("starts_at").toInstant()
        return BookingDto(rs.getLong("id"), rs.getString("parking_name"), rs.getString("address"), rs.getString("number"), start.toString(), rs.getTimestamp("ends_at").toInstant().toString(), rs.getInt("total_price"), rs.getString("status"), rs.getString("status") == "CONFIRMED" && start.isAfter(clock.instant()))
    }
    fun bookings(userId: Long): List<BookingDto> = read { query("$bookingSelect WHERE b.user_id=? ORDER BY b.created_at DESC,b.id DESC", userId, map = ::bookingDto) }
    fun booking(userId: Long, id: Long): BookingDto = read { query("$bookingSelect WHERE b.id=? AND b.user_id=?", id, userId, map = ::bookingDto).firstOrNull() } ?: throw Problem(404, "Бронирование не найдено")
    fun cancel(userId: Long, id: Long): BookingDto {
        transaction {
            val row = query("SELECT * FROM bookings WHERE id=? AND user_id=? FOR UPDATE", id, userId) { it.getString("status") to it.getTimestamp("starts_at").toInstant() }.firstOrNull() ?: throw Problem(404, "Бронирование не найдено")
            if (row.first != "CONFIRMED" || !row.second.isAfter(clock.instant())) throw Problem(409, "Эту бронь уже нельзя отменить")
            execute("UPDATE bookings SET status='CANCELLED',cancelled_at=? WHERE id=?", Timestamp.from(clock.instant()), id)
        }
        return booking(userId, id)
    }
    companion object {
        private val DUMMY_HASH = Passwords.hash("dummy-password-for-timing")
        private fun like(q: String) = "%${q.replace("!", "!!").replace("%", "!%").replace("_", "!_")}%"
    }
}
