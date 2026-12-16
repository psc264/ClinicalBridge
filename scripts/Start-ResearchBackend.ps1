param(
    [int]$Port = 8002
)

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot

$researchPath = Join-Path $projectRoot "src\clinicalbridge-research"

$python = Join-Path $researchPath ".venv\Scripts\python.exe"

if (-not (Test-Path $python)) {
    throw "Research Backend Python environment not found."
}

if (-not $env:POSTGRES_PASSWORD) {
    throw "POSTGRES_PASSWORD environment variable is not set."
}

Push-Location $researchPath

try {
    Write-Host "ClinicalBridge Research Backend"
    Write-Host "Applying database migrations..."

    & $python -m alembic upgrade head

    if ($LASTEXITCODE -ne 0) {
        throw "Database migration failed."
    }

    Write-Host "Database migrations complete."
    Write-Host "Starting Research Backend on port $Port..."

    & $python -m uvicorn `
        clinicalbridge_research.main:app `
        --host 127.0.0.1 `
        --port $Port

    if ($LASTEXITCODE -ne 0) {
        throw "Research Backend exited with an error."
    }
}
finally {
    Pop-Location
}