param([string]$PostgresBin = 'C:/Program Files/PostgreSQL/18/bin')
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$dataPath = Join-Path $projectRoot '.local/postgres/runtime'
& "$PostgresBin/pg_ctl.exe" -D $dataPath -m fast -w stop
