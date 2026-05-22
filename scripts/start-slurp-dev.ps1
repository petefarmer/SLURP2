# Start Django (SLURP web app + API) in a new PowerShell window.
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root 'backend_django'

if (-not (Test-Path (Join-Path $Backend 'run-server.ps1'))) {
    Write-Error "Could not find backend_django\run-server.ps1 (expected at: $Backend)"
}

Write-Host 'Opening Django in a new window (run-server.ps1)...'
Start-Process powershell -ArgumentList @(
    '-NoExit',
    '-Command',
    "Set-Location -LiteralPath '$Backend'; .\run-server.ps1"
)

Write-Host ''
Write-Host 'SLURP: http://127.0.0.1:8000/'
Write-Host 'Log in at http://127.0.0.1:8000/login/'
Write-Host ''
