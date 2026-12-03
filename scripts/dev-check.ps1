$ErrorActionPreference = "Stop"

Write-Host "=== CODEMIND AI Verification Suite ==="
$py = if (Test-Path ".venv\Scripts\python.exe") { ".\.venv\Scripts\python.exe" } else { "python" }

& $py scripts/verify_env.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

if (Test-Path ".venv\Scripts\ruff.exe") {
    Write-Host "Running ruff check..."
    .\.venv\Scripts\ruff.exe check .
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

if (Test-Path ".venv\Scripts\mypy.exe") {
    Write-Host "Running mypy..."
    .\.venv\Scripts\mypy.exe apps/api/src apps/worker/src packages/analysis-core/src packages/language-adapters/src packages/ai-core/src
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

Write-Host "Running pytest..."
& $py -m pytest tests -v
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

if (Get-Command pnpm -ErrorAction SilentlyContinue) {
    Write-Host "Running frontend typecheck, lint, and build..."
    pnpm run typecheck:web
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    pnpm run lint:web
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    pnpm run build:web
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
