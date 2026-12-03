param([string]$SdkPath = "$env:LOCALAPPDATA/Android/Sdk")
$ErrorActionPreference = 'Stop'
$adb = Join-Path $SdkPath 'platform-tools/adb.exe'
if (!(Test-Path -LiteralPath $adb)) { throw 'Не найден adb.exe. Укажите -SdkPath.' }
$deviceLines = & $adb devices
$serials = @($deviceLines | ForEach-Object { if ($_ -match '^(emulator-\d+)\s+device\b') { $Matches[1] } })
$targetSerial = $null
foreach ($serial in $serials) {
    $avdName = & $adb -s $serial emu avd name
    if ($avdName -contains 'Parkly_API35') { $targetSerial = $serial; break }
}
if (!$targetSerial) { throw 'Сначала запустите эмулятор Parkly_API35 в Android Studio.' }
if ((& $adb -s $targetSerial shell getprop sys.boot_completed) -ne '1') { throw 'Android ещё загружается. Повторите команду после загрузки.' }
$drawing = & $adb -s $targetSerial shell getprop debug.hwui.drawing_enabled
& $adb -s $targetSerial shell setprop debug.hwui.drawing_enabled true
if ($LASTEXITCODE -ne 0) { throw 'Не удалось включить отрисовку Android.' }
if ($drawing -notin @('true','1')) { & $adb -s $targetSerial shell am force-stop ru.parkly.android }
& $adb -s $targetSerial shell am start -n ru.parkly.android/.MainActivity
if ($LASTEXITCODE -ne 0) { throw 'Не удалось открыть Parkly. Установите app через Android Studio.' }
Write-Output 'Parkly открыт. Отрисовка интерфейса включена.'