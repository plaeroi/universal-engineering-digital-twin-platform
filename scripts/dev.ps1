$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $repoRoot
if (-not (Test-Path -LiteralPath '.venv/Scripts/python.exe')) {
    python -m venv .venv
}
& ./.venv/Scripts/python -m pip install -e './backend[dev]'
if ($LASTEXITCODE -ne 0) { throw 'Backend installation failed' }
Push-Location frontend
try {
    npm ci
    if ($LASTEXITCODE -ne 0) { throw 'Frontend installation failed' }
} finally { Pop-Location }
Write-Host 'Start backend: ./.venv/Scripts/python -m uvicorn uedtp.api:app --host 127.0.0.1 --port 8000'
Write-Host 'Start frontend in a second terminal: cd frontend; npm run dev -- --host 127.0.0.1'
