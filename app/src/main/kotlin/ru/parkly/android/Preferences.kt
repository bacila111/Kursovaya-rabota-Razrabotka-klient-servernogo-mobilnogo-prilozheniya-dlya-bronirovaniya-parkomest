package ru.parkly.android

import android.content.Context
import androidx.datastore.preferences.core.*
import androidx.datastore.preferences.preferencesDataStore
import kotlinx.coroutines.flow.map
import kotlinx.serialization.json.Json
import kotlinx.serialization.encodeToString
import kotlinx.serialization.decodeFromString
import ru.parkly.shared.ParkingDto

private val Context.settings by preferencesDataStore("parkly")
class Preferences(private val context: Context) {
    private val darkKey = booleanPreferencesKey("dark")
    val dark = context.settings.data.map { it[darkKey] ?: false }
    suspend fun dark(value: Boolean) { context.settings.edit { it[darkKey] = value } }
    fun history(userId: Long) = context.settings.data.map { prefs ->
        runCatching { Json.decodeFromString<List<ParkingDto>>(prefs[stringPreferencesKey("history_$userId")] ?: "[]") }.getOrDefault(emptyList())
    }
    suspend fun remember(userId: Long, parking: ParkingDto) {
        context.settings.edit {
            val key = stringPreferencesKey("history_$userId")
            val old = runCatching { Json.decodeFromString<List<ParkingDto>>(it[key] ?: "[]") }.getOrDefault(emptyList())
            it[key] = Json.encodeToString((listOf(parking) + old.filter { item -> item.id != parking.id }).take(10))
        }
    }
    suspend fun clearHistory(userId: Long) { context.settings.edit { it.remove(stringPreferencesKey("history_$userId")) } }
}
