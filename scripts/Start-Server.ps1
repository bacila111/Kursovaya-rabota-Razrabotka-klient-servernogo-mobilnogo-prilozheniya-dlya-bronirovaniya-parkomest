. "$PSScriptRoot/Environment.ps1"
Push-Location $projectRoot
try { & './gradlew.bat' :server:run --console=plain } finally { Pop-Location }
