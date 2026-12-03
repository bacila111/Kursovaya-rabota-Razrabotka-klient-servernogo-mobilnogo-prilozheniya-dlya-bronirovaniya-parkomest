@file:OptIn(androidx.compose.material3.ExperimentalMaterial3Api::class)

package ru.parkly.android

import android.app.DatePickerDialog
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.enableEdgeToEdge
import androidx.activity.compose.setContent
import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.ArrowBack
import androidx.compose.material.icons.automirrored.rounded.ArrowForward
import androidx.compose.material.icons.automirrored.rounded.List
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.*
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.navigation.compose.*
import ru.parkly.shared.*
import java.time.*
import java.time.format.DateTimeFormatter
import java.util.Locale

private val Green = Color(0xFF155C49)
private val Lime = Color(0xFFD7F4A5)
private val shape = RoundedCornerShape(24.dp)
private val Ru = Locale.forLanguageTag("ru-RU")
private fun time(value: String) = Instant.parse(value).atZone(Moscow).format(DateTimeFormatter.ofPattern("HH:mm", Ru))
private fun date(value: String) = Instant.parse(value).atZone(Moscow).format(DateTimeFormatter.ofPattern("d MMM", Ru))
private fun period(from: String, to: String) = "${date(from)}, ${time(from)} — ${if (date(from) != date(to)) date(to) + ", " else ""}${time(to)}"
private fun money(value: Int) = "${"%,d".format(Ru, value)} ₽"

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            val vm: AppViewModel = viewModel()
            SideEffect {
                val style = if (vm.dark) SystemBarStyle.dark(android.graphics.Color.TRANSPARENT)
                    else SystemBarStyle.light(android.graphics.Color.TRANSPARENT, android.graphics.Color.TRANSPARENT)
                enableEdgeToEdge(statusBarStyle = style, navigationBarStyle = style)
            }
            val colors = if (vm.dark) darkColorScheme(primary = Lime, onPrimary = Green,
                background = Color(0xFF121A17), surface = Color(0xFF1A2520), surfaceVariant = Color(0xFF26372E), secondaryContainer = Color(0xFF2A4135))
            else lightColorScheme(primary = Green, onPrimary = Color.White,
                background = Color(0xFFF5F6F0), surface = Color.White, surfaceVariant = Color(0xFFECF0E7), secondaryContainer = Color(0xFFE4EDDA))
            MaterialTheme(colorScheme = colors, typography = Typography()) { Parkly(vm) }
        }
    }
}

@Composable private fun Parkly(vm: AppViewModel) {
    if (vm.user == null) { AuthScreen(vm); return }
    val nav = rememberNavController()
    val stack by nav.currentBackStackEntryAsState()
    val route = stack?.destination?.route ?: "home"
    val root = route in listOf("home", "bookings", "profile")
    val snack = remember { SnackbarHostState() }
    LaunchedEffect(vm.error) { vm.error?.let { snack.showSnackbar(it); vm.clearError() } }
    fun go(target: String) { nav.navigate(target) { popUpTo("home"); launchSingleTop = true } }
    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        snackbarHost = { SnackbarHost(snack) },
        topBar = {
            Row(Modifier.fillMaxWidth().statusBarsPadding().padding(horizontal = 20.dp, vertical = 12.dp), verticalAlignment = Alignment.CenterVertically) {
                if (!root) IconButton(onClick = { nav.popBackStack() }) { Icon(Icons.AutoMirrored.Rounded.ArrowBack, "Назад") }
                Brand(36)
                Spacer(Modifier.weight(1f))
                Icon(Icons.Rounded.LocationOn, null, Modifier.size(16.dp), tint = MaterialTheme.colorScheme.primary)
                Text("Москва", style = MaterialTheme.typography.labelLarge)
            }
        },
        bottomBar = {
            if (root) NavigationBar(containerColor = MaterialTheme.colorScheme.surface) {
                listOf(Triple("home", "Парковки", Icons.Rounded.LocationOn), Triple("bookings", "Мои брони", Icons.AutoMirrored.Rounded.List), Triple("profile", "Профиль", Icons.Rounded.Person)).forEach { (target, title, icon) ->
                    NavigationBarItem(selected = route == target, onClick = { go(target) }, icon = { Icon(icon, title) }, label = { Text(title) })
                }
            }
        },
    ) { padding ->
        NavHost(nav, startDestination = "home", modifier = Modifier.padding(padding).fillMaxSize()) {
            composable("home") { HomeScreen(vm) { vm.openParking(it); nav.navigate("parking") } }
            composable("parking") { ParkingScreen(vm) { vm.selectSpace(it); nav.navigate("confirm") } }
            composable("confirm") { ConfirmationScreen(vm, back = { nav.popBackStack() }, check = { go("bookings") }) { vm.book { nav.navigate("booking") { popUpTo("home") } } } }
            composable("bookings") { BookingsScreen(vm) { vm.openBooking(it); nav.navigate("booking") } }
            composable("booking") { BookingScreen(vm) { go("bookings") } }
            composable("profile") { ProfileScreen(vm) }
        }
    }
}

@Composable private fun Brand(size: Int = 44) {
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(9.dp)) {
        Surface(color = Green, shape = RoundedCornerShape((size / 3).dp)) {
            Text("P", Modifier.size(size.dp).wrapContentSize(), color = Lime, fontSize = (size * .65).sp, fontWeight = FontWeight.Black)
        }
        Text("parkly", fontWeight = FontWeight.Bold, fontSize = 23.sp, color = MaterialTheme.colorScheme.onBackground)
    }
}

@Composable private fun AuthScreen(vm: AppViewModel) {
    var register by rememberSaveable { mutableStateOf(false) }
    var name by rememberSaveable { mutableStateOf("") }
    var email by rememberSaveable { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var confirm by remember { mutableStateOf("") }
    var visible by remember { mutableStateOf(false) }
    var localError by remember { mutableStateOf<String?>(null) }
    val keyboard = LocalSoftwareKeyboardController.current
    Surface(Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background) {
        Column(Modifier.fillMaxSize().safeDrawingPadding().imePadding().verticalScroll(rememberScrollState()).padding(28.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
            Spacer(Modifier.height(16.dp)); Brand(); Spacer(Modifier.height(20.dp))
            Text(if (register) "Начнём\nс знакомства." else "Меньше кругов.\nБольше времени.", fontSize = 36.sp, lineHeight = 40.sp, fontWeight = FontWeight.Bold, letterSpacing = (-1).sp)
            Text(if (register) "Создайте аккаунт, чтобы бронировать места" else "Найдите парковку и забронируйте\nсвоё место заранее.", color = MaterialTheme.colorScheme.onSurfaceVariant, lineHeight = 23.sp)
            Spacer(Modifier.height(8.dp))
            if (register) OutlinedTextField(value = name, onValueChange = { name = it }, label = { Text("Ваше имя") }, singleLine = true, modifier = Modifier.fillMaxWidth(), shape = RoundedCornerShape(16.dp), enabled = !vm.busy)
            OutlinedTextField(value = email, onValueChange = { email = it }, label = { Text("Электронная почта") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email, imeAction = ImeAction.Next), singleLine = true, modifier = Modifier.fillMaxWidth(), shape = RoundedCornerShape(16.dp), enabled = !vm.busy)
            OutlinedTextField(value = password, onValueChange = { password = it }, label = { Text("Пароль") }, supportingText = { if (register) Text("От 8 до 128 символов") }, visualTransformation = if (visible) VisualTransformation.None else PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password), trailingIcon = { IconButton(onClick = { visible = !visible }) { Icon(if (visible) EyeOffIcon else EyeIcon, "Показать или скрыть пароль") } }, singleLine = true, modifier = Modifier.fillMaxWidth(), shape = RoundedCornerShape(16.dp), enabled = !vm.busy)
            if (register) OutlinedTextField(value = confirm, onValueChange = { confirm = it }, label = { Text("Повторите пароль") }, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password), singleLine = true, modifier = Modifier.fillMaxWidth(), shape = RoundedCornerShape(16.dp), enabled = !vm.busy)
            (localError ?: vm.error)?.let { Text(it, color = MaterialTheme.colorScheme.error) }
            Button(onClick = {
                localError = null; vm.clearError(); keyboard?.hide()
                if (register && password != confirm) localError = "Пароли не совпадают"
                else vm.authenticate(if (register) name else null, email, password) { password = ""; confirm = "" }
            }, enabled = !vm.busy && email.isNotBlank() && password.isNotBlank() && (!register || name.isNotBlank()), modifier = Modifier.fillMaxWidth().height(56.dp), shape = RoundedCornerShape(18.dp)) {
                if (vm.busy) CircularProgressIndicator(Modifier.size(22.dp), strokeWidth = 2.dp, color = MaterialTheme.colorScheme.onPrimary)
                else Text(if (register) "Создать аккаунт" else "Войти", fontWeight = FontWeight.Bold)
            }
            TextButton(onClick = { register = !register; localError = null; vm.clearError(); password = ""; confirm = "" }, enabled = !vm.busy, modifier = Modifier.align(Alignment.CenterHorizontally)) { Text(if (register) "Уже есть аккаунт? Войти" else "Нет аккаунта? Зарегистрироваться") }
            Text("Учебный сервис · Москва", Modifier.align(Alignment.CenterHorizontally), style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}

@Composable private fun HomeScreen(vm: AppViewModel, open: (ParkingDto) -> Unit) {
    var focused by remember { mutableStateOf(false) }
    var intervalDialog by remember { mutableStateOf(false) }
    val keyboard = LocalSoftwareKeyboardController.current
    val focus = LocalFocusManager.current
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(start = 20.dp, end = 20.dp, bottom = 24.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
        item {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("ПАРКОВКА БЕЗ ЛИШНИХ КРУГОВ", color = MaterialTheme.colorScheme.primary, fontSize = 10.sp, letterSpacing = 1.3.sp, fontWeight = FontWeight.Bold)
                Text("Ваше место\nуже рядом.", fontSize = 36.sp, lineHeight = 40.sp, letterSpacing = (-1).sp, fontWeight = FontWeight.Bold)
                Text("Выберите парковку. Остальное — пара нажатий.", style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
        }
        item {
            OutlinedTextField(value = vm.query, onValueChange = vm::query, modifier = Modifier.fillMaxWidth().onFocusChanged { focused = it.isFocused }, placeholder = { Text("Название или адрес парковки") }, leadingIcon = { Icon(Icons.Rounded.Search, null) }, trailingIcon = {
                if (vm.query.isNotEmpty()) IconButton(onClick = { vm.query(""); keyboard?.hide(); focus.clearFocus(); focused = false; vm.search() }) { Icon(Icons.Rounded.Close, "Очистить") }
            }, singleLine = true, shape = RoundedCornerShape(18.dp), keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search), keyboardActions = KeyboardActions(onSearch = { keyboard?.hide(); focus.clearFocus(); focused = false; vm.search() }))
        }
        item {
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlinedButton(onClick = { intervalDialog = true }, modifier = Modifier.weight(1f), shape = RoundedCornerShape(14.dp), contentPadding = PaddingValues(12.dp)) {
                    Icon(Icons.Rounded.DateRange, null, Modifier.size(18.dp)); Spacer(Modifier.width(6.dp))
                    Text(period(vm.from, vm.to), fontSize = 12.sp, maxLines = 2)
                }
                Button(onClick = { keyboard?.hide(); focus.clearFocus(); focused = false; vm.search() }, shape = RoundedCornerShape(14.dp), modifier = Modifier.height(48.dp)) { Text("Найти") }
            }
        }
        if (focused && vm.history.isNotEmpty()) {
            item {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("Недавно смотрели", Modifier.weight(1f), fontWeight = FontWeight.Bold)
                    TextButton(onClick = vm::clearHistory) { Text("Очистить историю", fontSize = 11.sp) }
                }
            }
            items(vm.history, key = { "history_${it.id}" }) { parking ->
                Surface(onClick = { keyboard?.hide(); focused = false; open(parking) }, shape = RoundedCornerShape(16.dp), color = MaterialTheme.colorScheme.surfaceVariant) {
                    Row(Modifier.fillMaxWidth().padding(14.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        Icon(Icons.Rounded.Refresh, null, tint = MaterialTheme.colorScheme.onSurfaceVariant)
                        Text(parking.name, Modifier.weight(1f)); Icon(Icons.AutoMirrored.Rounded.ArrowBack, null, Modifier.size(18.dp))
                    }
                }
            }
        }
        item {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Парковки в городе", Modifier.weight(1f), fontSize = 21.sp, fontWeight = FontWeight.Bold)
                Text("${vm.parks.size} варианта", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
        }
        when {
            vm.loading -> item { Loading() }
            vm.searchError != null -> item { EmptyState("Не удалось найти парковки", vm.searchError!!, "Обновить") { vm.search(retry = true) } }
            vm.parks.isEmpty() -> item { EmptyState("Ничего не найдено", "Попробуйте другое название или адрес") }
            else -> items(vm.parks, key = { it.id }) { ParkingCard(it) { open(it) } }
        }
        item { Text("Доступность по бронированиям учебной системы.\nВсе парковки работают круглосуточно.", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant, lineHeight = 17.sp) }
    }
    if (intervalDialog) IntervalDialog(vm.from, vm.to, close = { intervalDialog = false }) { start, end -> vm.interval(start, end); intervalDialog = false }
}

@Composable private fun ParkingCard(item: ParkingDto, click: () -> Unit) {
    Surface(onClick = click, shape = shape, color = MaterialTheme.colorScheme.surface) {
        Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Surface(color = MaterialTheme.colorScheme.secondaryContainer, shape = RoundedCornerShape(14.dp)) { Icon(Icons.Rounded.LocationOn, null, Modifier.padding(12.dp).size(24.dp), tint = MaterialTheme.colorScheme.primary) }
                Spacer(Modifier.weight(1f)); Availability(item.availableSpaces)
            }
            Text(item.name, fontSize = 23.sp, fontWeight = FontWeight.Bold)
            Text(item.address, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
            HorizontalDivider(color = MaterialTheme.colorScheme.surfaceVariant)
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(money(item.hourlyRate), fontSize = 21.sp, fontWeight = FontWeight.Bold)
                Text(" / час", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 13.sp)
                Spacer(Modifier.weight(1f)); Icon(Icons.AutoMirrored.Rounded.ArrowForward, "Открыть парковку", tint = MaterialTheme.colorScheme.primary)
            }
        }
    }
}

@Composable private fun Availability(count: Int) {
    Surface(color = if (count > 0) MaterialTheme.colorScheme.secondaryContainer else MaterialTheme.colorScheme.errorContainer, shape = RoundedCornerShape(50)) {
        Text(if (count > 0) "$count свободно" else "Мест нет", Modifier.padding(horizontal = 12.dp, vertical = 7.dp), fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
    }
}

@Composable private fun ParkingScreen(vm: AppViewModel, select: (SpaceDto) -> Unit) {
    val parking = vm.parking
    if (parking == null) { EmptyState("Выберите парковку", "Вернитесь к поиску парковок"); return }
    LazyColumn(contentPadding = PaddingValues(20.dp), verticalArrangement = Arrangement.spacedBy(18.dp)) {
        item {
            Surface(shape = shape, color = Green) {
                Column(Modifier.fillMaxWidth().padding(24.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    Icon(Icons.Rounded.LocationOn, null, Modifier.size(44.dp), tint = Lime)
                    Text(parking.name, color = Color.White, fontSize = 30.sp, fontWeight = FontWeight.Bold)
                    Text(parking.address, color = Color.White.copy(alpha = .8f))
                    Text("${money(parking.hourlyRate)} / час · круглосуточно", color = Lime, fontWeight = FontWeight.SemiBold)
                }
            }
        }
        item { Text(parking.description, color = MaterialTheme.colorScheme.onSurfaceVariant, lineHeight = 24.sp) }
        item { InfoRow("Ваш интервал", period(vm.from, vm.to)) }
        item { Text("Выберите место", fontSize = 23.sp, fontWeight = FontWeight.Bold) }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(18.dp)) {
                Text("● Свободно", color = MaterialTheme.colorScheme.primary, fontSize = 12.sp)
                Text("○ Занято", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 12.sp)
            }
        }
        if (vm.loading) item { Loading() }
        else if (vm.spacesError != null) item { EmptyState("Не удалось загрузить места", vm.spacesError!!, "Обновить", vm::loadSpaces) }
        else {
            items(vm.spaces.chunked(3)) { row ->
                Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    row.forEach { space ->
                        Surface(onClick = { select(space) }, enabled = space.available, shape = RoundedCornerShape(16.dp), color = if (space.available) MaterialTheme.colorScheme.secondaryContainer else MaterialTheme.colorScheme.surfaceVariant, modifier = Modifier.weight(1f)) {
                            Column(Modifier.padding(vertical = 18.dp), horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(6.dp)) {
                                Icon(CarIcon, null, tint = if (space.available) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant.copy(alpha = .4f))
                                Text(space.number, fontWeight = FontWeight.Bold)
                                Text(if (space.available) "Выбрать" else "Занято", fontSize = 10.sp)
                            }
                        }
                    }
                    repeat(3 - row.size) { Spacer(Modifier.weight(1f)) }
                }
            }
            if (vm.spaces.none { it.available }) item { EmptyState("Свободных мест нет", "Вернитесь к поиску и измените интервал") }
        }
    }
}

@Composable private fun ConfirmationScreen(vm: AppViewModel, back: () -> Unit, check: () -> Unit, confirm: () -> Unit) {
    val parking = vm.parking
    val space = vm.space
    if (parking == null || space == null) { EmptyState("Выберите другое место", "Доступность могла измениться", "К выбору места", back); return }
    val minutes = Duration.between(Instant.parse(vm.from), Instant.parse(vm.to)).toMinutes()
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(22.dp)) {
        Text("Всё готово\nк вашей поездке.", fontSize = 32.sp, lineHeight = 36.sp, fontWeight = FontWeight.Bold)
        Surface(shape = shape, color = MaterialTheme.colorScheme.surface) {
            Column(Modifier.padding(22.dp), verticalArrangement = Arrangement.spacedBy(18.dp)) {
                Text(parking.name, fontSize = 23.sp, fontWeight = FontWeight.Bold)
                Text(parking.address, color = MaterialTheme.colorScheme.onSurfaceVariant)
                HorizontalDivider()
                InfoRow("Парковочное место", space.number)
                InfoRow("Начало · МСК", "${date(vm.from)}, ${time(vm.from)}")
                InfoRow("Окончание · МСК", "${date(vm.to)}, ${time(vm.to)}")
                InfoRow("Тариф", "${money(parking.hourlyRate)} / час")
                HorizontalDivider()
                InfoRow("Итого", money((minutes * parking.hourlyRate / 60).toInt()))
            }
        }
        Text("Учебное бронирование без оплаты. Отменить бронь можно до начала выбранного времени.", color = MaterialTheme.colorScheme.onSurfaceVariant, lineHeight = 22.sp, fontSize = 13.sp)
        if (vm.needsBookingCheck) {
            Text("Ответ сервера не получен. Проверьте список броней перед повторной попыткой.", color = MaterialTheme.colorScheme.error)
            PrimaryButton("Проверить мои брони", click = check)
        } else PrimaryButton("Забронировать место", vm.busy, confirm)
    }
}

@Composable private fun BookingsScreen(vm: AppViewModel, open: (BookingDto) -> Unit) {
    LaunchedEffect(Unit) { vm.loadBookings() }
    LazyColumn(contentPadding = PaddingValues(20.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
        item {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Мои брони", Modifier.weight(1f), fontSize = 30.sp, fontWeight = FontWeight.Bold)
                IconButton(onClick = vm::loadBookings) { Icon(Icons.Rounded.Refresh, "Обновить") }
            }
        }
        when {
            vm.loading -> item { Loading() }
            vm.bookingsError != null -> item { EmptyState("Не удалось загрузить брони", vm.bookingsError!!, "Обновить", vm::loadBookings) }
            vm.bookings.isEmpty() -> item { EmptyState("Пока без броней", "Найдите парковку и выберите удобное место") }
            else -> items(vm.bookings, key = { it.id }) { booking ->
                Surface(onClick = { open(booking) }, color = MaterialTheme.colorScheme.surface, shape = shape) {
                    Column(Modifier.fillMaxWidth().padding(20.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        Text(bookingStatus(booking), color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.labelLarge)
                        Text(booking.parkingName, fontSize = 22.sp, fontWeight = FontWeight.Bold)
                        Text("Место ${booking.spaceNumber} · ${money(booking.totalPrice)}", fontWeight = FontWeight.SemiBold)
                        Text(period(booking.startsAt, booking.endsAt), style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            }
        }
    }
}

private fun bookingStatus(item: BookingDto): String = when {
    item.status == "CANCELLED" -> "Отменена"
    Instant.parse(item.endsAt).isBefore(Instant.now()) -> "Завершена"
    Instant.parse(item.startsAt).isAfter(Instant.now()) -> "Предстоящая"
    else -> "Действует сейчас"
}

@Composable private fun BookingScreen(vm: AppViewModel, all: () -> Unit) {
    val item = vm.currentBooking
    var askCancel by remember { mutableStateOf(false) }
    if (item == null) { EmptyState("Бронирование не выбрано", "Откройте его в списке", "Мои брони", all); return }
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(20.dp)) {
        Surface(color = MaterialTheme.colorScheme.secondaryContainer, shape = shape) {
            Column(Modifier.fillMaxWidth().padding(24.dp), horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Icon(if (item.status == "CANCELLED") Icons.Rounded.Close else Icons.Rounded.CheckCircle, null, Modifier.size(48.dp), tint = MaterialTheme.colorScheme.primary)
                Text(bookingStatus(item), fontSize = 28.sp, fontWeight = FontWeight.Bold)
                Text("Бронирование № ${item.id}", color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
        }
        Text(item.parkingName, fontSize = 26.sp, fontWeight = FontWeight.Bold)
        Text(item.address, color = MaterialTheme.colorScheme.onSurfaceVariant)
        InfoRow("Место", item.spaceNumber)
        InfoRow("Начало · МСК", "${date(item.startsAt)}, ${time(item.startsAt)}")
        InfoRow("Окончание · МСК", "${date(item.endsAt)}, ${time(item.endsAt)}")
        InfoRow("Стоимость", money(item.totalPrice))
        Text("Денежные средства не списываются: это учебный сервис.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        if (item.canCancel && Instant.parse(item.startsAt).isAfter(Instant.now())) OutlinedButton(onClick = { askCancel = true }, enabled = !vm.busy, modifier = Modifier.fillMaxWidth().height(52.dp), shape = RoundedCornerShape(16.dp)) { Text(if (vm.busy) "Отменяем…" else "Отменить бронирование") }
        TextButton(onClick = all, modifier = Modifier.align(Alignment.CenterHorizontally)) { Text("Все мои брони") }
    }
    if (askCancel) AlertDialog(onDismissRequest = { askCancel = false }, title = { Text("Отменить бронь?") }, text = { Text("Место ${item.spaceNumber} станет доступно другим пользователям.") }, confirmButton = { TextButton(onClick = { askCancel = false; vm.cancelBooking() }) { Text("Отменить бронь") } }, dismissButton = { TextButton(onClick = { askCancel = false }) { Text("Оставить") } })
}

@Composable private fun ProfileScreen(vm: AppViewModel) {
    var logout by remember { mutableStateOf(false) }
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(24.dp)) {
        Text("Профиль", fontSize = 30.sp, fontWeight = FontWeight.Bold)
        Surface(shape = shape, color = MaterialTheme.colorScheme.surface) {
            Column(Modifier.fillMaxWidth().padding(24.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Icon(Icons.Rounded.AccountCircle, null, Modifier.size(48.dp), tint = MaterialTheme.colorScheme.primary)
                Text(vm.user?.name.orEmpty(), fontSize = 24.sp, fontWeight = FontWeight.Bold)
                Text(vm.user?.email.orEmpty(), color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
        }
        Row(verticalAlignment = Alignment.CenterVertically) {
            Icon(Icons.Rounded.Settings, null); Spacer(Modifier.width(12.dp))
            Text("Тёмная тема", Modifier.weight(1f)); Switch(checked = vm.dark, onCheckedChange = vm::theme)
        }
        HorizontalDivider()
        Text("О приложении", fontWeight = FontWeight.Bold)
        Text("Parkly 1.0\nБронирование парковочных мест\n\nУчебный клиент-серверный проект.\nВремя парковок указано по Москве.", lineHeight = 25.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
        OutlinedButton(onClick = { logout = true }, modifier = Modifier.fillMaxWidth().height(52.dp), shape = RoundedCornerShape(16.dp)) { Text("Выйти из аккаунта") }
    }
    if (logout) AlertDialog(onDismissRequest = { logout = false }, title = { Text("Выйти из аккаунта?") }, text = { Text("Ваши бронирования сохранятся на сервере.") }, confirmButton = { TextButton(onClick = vm::logout) { Text("Выйти") } }, dismissButton = { TextButton(onClick = { logout = false }) { Text("Остаться") } })
}

@Composable private fun InfoRow(label: String, value: String) {
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(16.dp)) {
        Text(label, Modifier.weight(1f), color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 13.sp)
        Text(value, Modifier.weight(1.2f), fontWeight = FontWeight.SemiBold, textAlign = TextAlign.End, fontSize = 14.sp)
    }
}
@Composable private fun PrimaryButton(label: String, busy: Boolean = false, click: () -> Unit) {
    Button(onClick = click, enabled = !busy, modifier = Modifier.fillMaxWidth().height(56.dp), shape = RoundedCornerShape(18.dp)) {
        if (busy) CircularProgressIndicator(Modifier.size(22.dp), color = MaterialTheme.colorScheme.onPrimary, strokeWidth = 2.dp)
        else Text(label, fontWeight = FontWeight.Bold)
    }
}
@Composable private fun Loading() { Box(Modifier.fillMaxWidth().padding(36.dp), contentAlignment = Alignment.Center) { CircularProgressIndicator() } }
@Composable private fun EmptyState(title: String, description: String, action: String? = null, click: () -> Unit = {}) {
    Column(Modifier.fillMaxWidth().padding(vertical = 32.dp, horizontal = 20.dp), horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Icon(Icons.Rounded.LocationOn, null, Modifier.size(42.dp), tint = MaterialTheme.colorScheme.primary)
        Text(title, fontSize = 21.sp, fontWeight = FontWeight.Bold, textAlign = TextAlign.Center)
        Text(description, color = MaterialTheme.colorScheme.onSurfaceVariant, textAlign = TextAlign.Center)
        if (action != null) Button(onClick = click) { Text(action) }
    }
}

@Composable private fun IntervalDialog(from: String, to: String, close: () -> Unit, save: (Instant, Instant) -> Unit) {
    var start by remember { mutableStateOf(Instant.parse(from).atZone(Moscow)) }
    var end by remember { mutableStateOf(Instant.parse(to).atZone(Moscow)) }
    val error = when {
        !start.toInstant().isAfter(Instant.now()) -> "Выберите время в будущем"
        !end.isAfter(start) -> "Окончание должно быть позже начала"
        Duration.between(start, end).toMinutes() > 10080 -> "Максимальная продолжительность — 7 дней"
        else -> null
    }
    AlertDialog(onDismissRequest = close, title = { Text("Когда нужна парковка?") }, text = {
        Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
            Text("Московское время · шаг 30 минут", style = MaterialTheme.typography.bodySmall)
            MomentPicker("Начало", start) { start = it }
            MomentPicker("Окончание", end) { end = it }
            error?.let { Text(it, color = MaterialTheme.colorScheme.error, fontSize = 12.sp) }
        }
    }, confirmButton = { TextButton(onClick = { save(start.toInstant(), end.toInstant()) }, enabled = error == null) { Text("Применить") } }, dismissButton = { TextButton(onClick = close) { Text("Отмена") } })
}
@Composable private fun MomentPicker(label: String, value: ZonedDateTime, change: (ZonedDateTime) -> Unit) {
    val context = LocalContext.current
    var timeMenu by remember { mutableStateOf(false) }
    Column {
        Text(label, fontWeight = FontWeight.Bold)
        Row(verticalAlignment = Alignment.CenterVertically) {
            TextButton(onClick = {
                DatePickerDialog(context, { _, y, m, d -> change(value.withYear(y).withMonth(m + 1).withDayOfMonth(1).withDayOfMonth(d)) }, value.year, value.monthValue - 1, value.dayOfMonth).show()
            }) { Icon(Icons.Rounded.DateRange, null, Modifier.size(18.dp)); Spacer(Modifier.width(6.dp)); Text(value.format(DateTimeFormatter.ofPattern("d MMM yyyy", Ru))) }
            Box {
                TextButton(onClick = { timeMenu = true }) { Text(value.format(DateTimeFormatter.ofPattern("HH:mm"))) }
                DropdownMenu(expanded = timeMenu, onDismissRequest = { timeMenu = false }, modifier = Modifier.heightIn(max = 250.dp)) {
                    repeat(48) { n -> DropdownMenuItem(text = { Text("%02d:%02d".format(n / 2, n % 2 * 30)) }, onClick = { change(value.withHour(n / 2).withMinute(n % 2 * 30).withSecond(0).withNano(0)); timeMenu = false }) }
                }
            }
        }
    }
}
