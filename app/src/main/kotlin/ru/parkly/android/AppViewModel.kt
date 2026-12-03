package ru.parkly.android

import android.app.Application
import androidx.compose.runtime.*
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.collectLatest
import ru.parkly.shared.*
import java.time.*

val Moscow: ZoneId = ZoneId.of("Europe/Moscow")
private fun nextSlot(): Instant = Instant.ofEpochSecond((Instant.now().epochSecond / 1800 + 1) * 1800)

class AppViewModel(app: Application, private val saved: SavedStateHandle) : AndroidViewModel(app) {
    private val api = Api()
    private val prefs = Preferences(app)
    var user by mutableStateOf<UserDto?>(null); private set
    var dark by mutableStateOf(false); private set
    var query by mutableStateOf(saved.get<String>("query") ?: ""); private set
    var from by mutableStateOf(saved.get<String>("from") ?: nextSlot().toString()); private set
    var to by mutableStateOf(saved.get<String>("to") ?: Instant.parse(from).plusSeconds(3600).toString()); private set
    var parks by mutableStateOf<List<ParkingDto>>(emptyList()); private set
    var history by mutableStateOf<List<ParkingDto>>(emptyList()); private set
    var spaces by mutableStateOf<List<SpaceDto>>(emptyList()); private set
    var bookings by mutableStateOf<List<BookingDto>>(emptyList()); private set
    var parking by mutableStateOf<ParkingDto?>(null); private set
    var space by mutableStateOf<SpaceDto?>(null); private set
    var currentBooking by mutableStateOf<BookingDto?>(null); private set
    var loading by mutableStateOf(false); private set
    var busy by mutableStateOf(false); private set
    var searchError by mutableStateOf<String?>(null); private set
    var spacesError by mutableStateOf<String?>(null); private set
    var bookingsError by mutableStateOf<String?>(null); private set
    var error by mutableStateOf<String?>(null); private set
    var needsBookingCheck by mutableStateOf(false); private set
    private var searchJob: Job? = null
    private var historyJob: Job? = null
    private var lastSearch = Triple(query, from, to)

    init { viewModelScope.launch { prefs.dark.collectLatest { dark = it } } }
    fun query(value: String) { query = value; saved["query"] = value }
    fun interval(start: Instant, end: Instant) {
        from = start.toString(); to = end.toString(); saved["from"] = from; saved["to"] = to
        search()
    }
    fun theme(value: Boolean) { viewModelScope.launch { prefs.dark(value) } }
    fun clearError() { error = null }
    private fun message(e: Exception): String {
        if (e is ApiException && e.code == 401) logout()
        return if (e is ApiException) e.message.orEmpty() else "Не удалось связаться с сервером. Проверьте подключение"
    }
    fun authenticate(name: String?, email: String, password: String, done: () -> Unit) {
        if (busy) return
        busy = true; error = null
        viewModelScope.launch {
            try {
                val auth = if (name == null) api.login(email, password) else api.register(name, email, password)
                api.token = auth.token; user = auth.user
                historyJob?.cancel()
                historyJob = viewModelScope.launch { prefs.history(auth.user.id).collectLatest { history = it } }
                // A restored interval may already have expired while the app was closed.
                if (!Instant.parse(from).isAfter(Instant.now())) {
                    from = nextSlot().toString(); to = Instant.parse(from).plusSeconds(3600).toString()
                    saved["from"] = from; saved["to"] = to
                }
                search(); done()
            } catch (e: CancellationException) { throw e }
            catch (e: Exception) { error = message(e) }
            finally { busy = false }
        }
    }
    fun logout() {
        searchJob?.cancel(); historyJob?.cancel(); api.token = null; user = null
        history = emptyList(); parks = emptyList(); bookings = emptyList(); spaces = emptyList()
        parking = null; space = null; currentBooking = null; needsBookingCheck = false
        searchError = null; bookingsError = null; spacesError = null
    }
    fun search(retry: Boolean = false) {
        if (user == null) return
        if (!retry) lastSearch = Triple(query, from, to)
        val args = lastSearch
        searchJob?.cancel()
        searchJob = viewModelScope.launch {
            loading = true; searchError = null
            try { parks = api.parkings(args.first.trim(), args.second, args.third) }
            catch (e: CancellationException) { throw e }
            catch (e: Exception) { searchError = message(e) }
            finally { loading = false }
        }
    }
    fun openParking(item: ParkingDto) {
        parking = item; space = null; spaces = emptyList(); spacesError = null
        user?.id?.let { id -> viewModelScope.launch { prefs.remember(id, item) } }
        loadSpaces()
    }
    fun loadSpaces() {
        val id = parking?.id ?: return
        viewModelScope.launch {
            loading = true; spacesError = null
            try { spaces = api.spaces(id, from, to) }
            catch (e: CancellationException) { throw e }
            catch (e: Exception) { spacesError = message(e) }
            finally { loading = false }
        }
    }
    fun selectSpace(item: SpaceDto) { space = item; needsBookingCheck = false }
    fun clearHistory() { user?.id?.let { id -> viewModelScope.launch { prefs.clearHistory(id) } } }
    fun book(done: () -> Unit) {
        val selected = space ?: return
        if (busy || needsBookingCheck) return
        busy = true; error = null
        viewModelScope.launch {
            try { currentBooking = api.book(selected.id, from, to); done() }
            catch (e: CancellationException) { throw e }
            catch (e: Exception) {
                error = message(e)
                if (e is ApiException && e.code == 409) { space = null; loadSpaces() }
                else if (e !is ApiException || e.code >= 500) needsBookingCheck = true
            } finally { busy = false }
        }
    }
    fun loadBookings() {
        viewModelScope.launch {
            loading = true; bookingsError = null
            try { bookings = api.bookings(); needsBookingCheck = false }
            catch (e: CancellationException) { throw e }
            catch (e: Exception) { bookingsError = message(e) }
            finally { loading = false }
        }
    }
    fun openBooking(item: BookingDto) { currentBooking = item }
    fun cancelBooking() {
        val item = currentBooking ?: return
        if (busy) return
        busy = true
        viewModelScope.launch {
            try { currentBooking = api.cancel(item.id); loadBookings() }
            catch (e: CancellationException) { throw e }
            catch (e: Exception) { error = message(e) }
            finally { busy = false }
        }
    }
    override fun onCleared() { api.close(); super.onCleared() }
}
