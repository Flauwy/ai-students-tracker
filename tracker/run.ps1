$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$python = Join-Path $root "venv\Scripts\python.exe"

if (-not (Test-Path $python)) {
    throw "Не найдено виртуальное окружение: $python`nСоздайте его: python -m venv venv; .\venv\Scripts\python.exe -m pip install -r requirements.txt"
}

if (-not (Test-Path (Join-Path $root ".env"))) {
    Copy-Item (Join-Path $root ".env.example") (Join-Path $root ".env")
    Write-Host "Создан .env из .env.example" -ForegroundColor Yellow
}

Push-Location $root
try {
    & $python -m app.cli
}
finally {
    Pop-Location
}
