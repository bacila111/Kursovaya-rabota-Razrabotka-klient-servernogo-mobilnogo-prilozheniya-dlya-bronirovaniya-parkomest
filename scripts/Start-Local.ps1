param(
    [string]$PostgresBin = 'C:/Program Files/PostgreSQL/18/bin',
    [switch]$DatabaseOnly
)
. "$PSScriptRoot/Environment.ps1"
Push-Location $projectRoot
try {
    $dataPath = Join-Path $projectRoot '.local/postgres/runtime'
    $passwordPath = Join-Path $projectRoot '.local/postgres/password'
    New-Item -ItemType Directory -Force (Split-Path $dataPath -Parent) | Out-Null
    if (!(Test-Path -LiteralPath (Join-Path $dataPath 'PG_VERSION'))) {
        Set-Content -LiteralPath $passwordPath -Value $env:DB_PASSWORD -Encoding ascii
        & "$PostgresBin/initdb.exe" -D $dataPath -U parkly "--pwfile=$passwordPath" --auth-host=scram-sha-256 --auth-local=trust --encoding=UTF8 --locale=C
        if ($LASTEXITCODE -ne 0) { throw 'Не удалось инициализировать PostgreSQL' }
    }
    & "$PostgresBin/pg_ctl.exe" -D $dataPath status *> $null
    if ($LASTEXITCODE -ne 0) {
        & "$PostgresBin/pg_ctl.exe" -D $dataPath -l (Join-Path $projectRoot '.local/postgres/server.log') -o '-p 55432 -h 127.0.0.1' -w start
        if ($LASTEXITCODE -ne 0) { throw 'Не удалось запустить PostgreSQL. Проверьте .local/postgres/server.log' }
    }
    $env:PGPASSWORD = $env:DB_PASSWORD
    $exists = & "$PostgresBin/psql.exe" -h 127.0.0.1 -p 55432 -U parkly -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='parkly'"
    if ($LASTEXITCODE -ne 0) { throw 'Не удалось подключиться к локальной БД' }
    if ($exists -ne '1') {
        & "$PostgresBin/createdb.exe" -h 127.0.0.1 -p 55432 -U parkly parkly
        if ($LASTEXITCODE -ne 0) { throw 'Не удалось создать БД parkly' }
    }
    Remove-Item Env:PGPASSWORD
    if (!$DatabaseOnly) { & './gradlew.bat' :server:run --console=plain }
} finally { Pop-Location }
