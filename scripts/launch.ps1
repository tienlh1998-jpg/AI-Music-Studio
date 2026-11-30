# Launches AI Music Studio using the local virtual environment
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    Write-Error "Virtual environment not found at $Python. Run installation steps in docs/INSTALLATION.md."
}
Push-Location $RepoRoot
try {
    & $Python -m app.main @args
} finally {
    Pop-Location
}
