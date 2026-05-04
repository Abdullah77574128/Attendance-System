param(
    [switch]$NoInstall
)

$ErrorActionPreference = "Stop"

$ProjectDir = $PSScriptRoot
$BackendVenv = Join-Path $ProjectDir ".venv-win"
$BackendPython = Join-Path $BackendVenv "Scripts\python.exe"
$FrontendDir = Join-Path $ProjectDir "frontend"
$BackendHealthUrl = "http://127.0.0.1:8000/api/v1/health"

Write-Host "Starting Windows-native backend and frontend from:"
Write-Host $ProjectDir
Write-Host ""

if (-not (Test-Path $BackendPython)) {
    Write-Host "Creating Windows virtual environment with Python 3.11..."
    if (Get-Command uv -ErrorAction SilentlyContinue) {
        & uv venv --python 3.11 $BackendVenv
        & $BackendPython -m ensurepip --upgrade
    } else {
        & py -3.11 -m venv $BackendVenv
    }
}

if (-not $NoInstall) {
    Write-Host "Installing backend dependencies..."
    & $BackendPython -m pip install --upgrade pip
    & $BackendPython -m pip install -r (Join-Path $ProjectDir "requirements.txt")

    Write-Host "Installing frontend dependencies..."
    Push-Location $FrontendDir
    try {
        & npm install
    } finally {
        Pop-Location
    }
}

Write-Host ""
Write-Host "Backend:  http://localhost:8000"
Write-Host "Frontend: http://localhost:5173"
Write-Host "Press Ctrl+C to stop both."
Write-Host ""

$backend = $null

try {
    $backend = Start-Process `
        -FilePath $BackendPython `
        -ArgumentList @("-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000") `
        -WorkingDirectory $ProjectDir `
        -NoNewWindow `
        -PassThru

    Write-Host "Waiting for backend health check..."
    $backendReady = $false
    for ($attempt = 1; $attempt -le 60; $attempt++) {
        if ($backend.HasExited) {
            throw "Backend exited before it became ready. Exit code: $($backend.ExitCode)"
        }

        try {
            $health = Invoke-RestMethod -Uri $BackendHealthUrl -TimeoutSec 1
            if ($health.status -eq "ok") {
                $backendReady = $true
                break
            }
        } catch {
            Start-Sleep -Seconds 1
        }
    }

    if (-not $backendReady) {
        throw "Backend did not become ready at $BackendHealthUrl within 60 seconds."
    }

    Write-Host "Backend is ready."
    Write-Host ""

    Push-Location $FrontendDir
    try {
        & npm run dev -- --host 0.0.0.0
    } finally {
        Pop-Location
    }
} finally {
    if ($backend -and -not $backend.HasExited) {
        Write-Host ""
        Write-Host "Stopping backend..."
        Stop-Process -Id $backend.Id -Force
    }
}
