$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$requiredFiles = @(
    (Join-Path $root "docker-compose.yml"),
    (Join-Path $root ".env.example"),
    (Join-Path $root "backend\Dockerfile"),
    (Join-Path $root "backend\entrypoint.sh"),
    (Join-Path $root "frontend\Dockerfile"),
    (Join-Path $root "frontend\nginx.conf")
)
foreach ($file in $requiredFiles) {
    if (-not (Test-Path -LiteralPath $file)) {
        throw "Missing required file: $file"
    }
}

$compose = [IO.File]::ReadAllText((Join-Path $root "docker-compose.yml"))
$nginx = [IO.File]::ReadAllText((Join-Path $root "frontend\nginx.conf"))
$envExample = [IO.File]::ReadAllText((Join-Path $root ".env.example"))

foreach ($service in @("db:", "redis:", "backend:", "celery-worker:", "celery-beat:", "frontend:")) {
    if (-not $compose.Contains($service)) {
        throw "Missing Compose service: $service"
    }
}

foreach ($text in @("backend_static:/app/staticfiles", "backend_static:/usr/share/nginx/static:ro")) {
    if (-not $compose.Contains($text)) {
        throw "Missing Compose mount: $text"
    }
}

foreach ($text in @("location /api/", "location /static/", "alias /usr/share/nginx/static/")) {
    if (-not $nginx.Contains($text)) {
        throw "Missing Nginx directive: $text"
    }
}

foreach ($key in @(
    "POSTGRES_DB",
    "POSTGRES_USER",
    "POSTGRES_PASSWORD",
    "DJANGO_SECRET_KEY",
    "DJANGO_ALLOWED_HOSTS",
    "CORS_ALLOWED_ORIGINS",
    "BOOTSTRAP_ADMIN_EMAIL",
    "BOOTSTRAP_ADMIN_PASSWORD"
)) {
    if (-not $envExample.Contains("$key=")) {
        throw "Missing env key: $key"
    }
}

if ($envExample -match "change-this|ChangeMe123!") {
    Write-Host "Warning: replace template secrets before deployment."
}

Write-Host "Deployment configuration validation passed."
