$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"
$cacheRoot = Join-Path $root "frontend"
$tempRoot = Join-Path $cacheRoot ".tmp"
$npmCacheRoot = Join-Path $cacheRoot ".npm-cache"

New-Item -ItemType Directory -Force -Path $tempRoot | Out-Null
New-Item -ItemType Directory -Force -Path $npmCacheRoot | Out-Null

$env:TEMP = $tempRoot
$env:TMP = $tempRoot
$env:npm_config_cache = $npmCacheRoot

& powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root "validate-deployment.ps1")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

& $python -m pip check
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Push-Location (Join-Path $root "backend")
try {
    & $python manage.py check
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $python manage.py makemigrations --check --dry-run
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $python manage.py test apps.core.tests --settings=config.settings.test --verbosity=1
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $python manage.py smoke_api
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
finally {
    Pop-Location
}

Push-Location (Join-Path $root "frontend")
try {
    & npm.cmd run typecheck
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & npm.cmd run build:vite
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
finally {
    Pop-Location
}

Write-Host "All RiskSphere checks passed."
