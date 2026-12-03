$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$envFile = Join-Path $projectRoot '.env'
if (!(Test-Path -LiteralPath $envFile)) {
    $secretBytes = New-Object byte[] 40
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create(); try { $rng.GetBytes($secretBytes) } finally { $rng.Dispose() }
    $password = [Convert]::ToBase64String($secretBytes)
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create(); try { $rng.GetBytes($secretBytes) } finally { $rng.Dispose() }
    $secret = [Convert]::ToBase64String($secretBytes)
    @("DB_PASSWORD=$password", "JWT_SECRET=$secret", 'DB_USER=parkly', 'DB_URL=jdbc:postgresql://localhost:55432/parkly') |
        Set-Content -LiteralPath $envFile -Encoding ascii
}
foreach ($line in Get-Content -LiteralPath $envFile) {
    if ($line -match '^(DB_PASSWORD|JWT_SECRET|DB_USER|DB_URL)=(.*)$') {
        [Environment]::SetEnvironmentVariable($Matches[1], $Matches[2], 'Process')
    }
}
if (!$env:DB_PASSWORD -or !$env:JWT_SECRET) { throw 'В .env нужны DB_PASSWORD и JWT_SECRET' }
if (!$env:JAVA_HOME -and (Test-Path 'C:/Program Files/Android/Android Studio/jbr')) {
    $env:JAVA_HOME = 'C:/Program Files/Android/Android Studio/jbr'
}
