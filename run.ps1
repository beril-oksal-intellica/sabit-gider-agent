Set-Location $PSScriptRoot
if (-not (Test-Path .venv)) { python -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -q -r requirements.txt
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
    Write-Host "Open .env, set LLM_API_KEY, then run this command again."
    exit
}
.\.venv\Scripts\python.exe web.py --demo
