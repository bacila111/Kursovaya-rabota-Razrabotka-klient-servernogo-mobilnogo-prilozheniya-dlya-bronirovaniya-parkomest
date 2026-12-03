param([string]$PostgresBin = 'C:/Program Files/PostgreSQL/18/bin')
. "$PSScriptRoot/Environment.ps1"
$env:PGPASSWORD = $env:DB_PASSWORD
$exists = & "$PostgresBin/psql.exe" -h 127.0.0.1 -p 55432 -U parkly -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='parkly_test'"
if ($LASTEXITCODE -ne 0) { throw 'Сначала запустите локальную БД через scripts/Start-Local.ps1 -DatabaseOnly' }
if ($exists -ne '1') {
    & "$PostgresBin/createdb.exe" -h 127.0.0.1 -p 55432 -U parkly parkly_test
    if ($LASTEXITCODE -ne 0) { throw 'Не удалось создать parkly_test' }
}
Remove-Item Env:PGPASSWORD
$env:DB_TEST_URL = 'jdbc:postgresql://localhost:55432/parkly_test'
Push-Location $projectRoot
try {
    & './gradlew.bat' :server:installDist :server:test :server:integrationTest :app:assembleDebug :app:assembleDebugAndroidTest :app:lintDebug --console=plain
    if ($LASTEXITCODE -ne 0) { throw 'Проверки завершились с ошибкой' }
} finally { Pop-Location }
