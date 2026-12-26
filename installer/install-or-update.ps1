param(
  [string]$InstallDir = "$env:LOCALAPPDATA\MNG-ERP"
)

$ErrorActionPreference = "Stop"

Write-Host "=== MNG ERP Installer / Updater ===" -ForegroundColor Cyan

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
  Write-Error "Docker Desktop belum terpasang. Install Docker Desktop terlebih dahulu."
}

New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
Set-Location $InstallDir

if (-not (Test-Path ".env")) {
  if (Test-Path ".env.example") {
    Copy-Item ".env.example" ".env"
  } else {
    @"
POSTGRES_USER=mng
POSTGRES_PASSWORD=mng
POSTGRES_DB=mng_erp
POSTGRES_PORT=5432
REDIS_PORT=6379
APP_PORT=8000
DATABASE_URL=postgresql+psycopg://mng:mng@db:5432/mng_erp
REDIS_URL=redis://redis:6379/0
SECRET_KEY=change-this-in-production
"@ | Set-Content -Path ".env" -Encoding UTF8
  }
  Write-Host "File .env dibuat di $InstallDir\.env (cek kembali sebelum produksi)." -ForegroundColor Yellow
}

docker compose up -d --build

Write-Host "Menunggu API siap di http://127.0.0.1:8000/health ..." -ForegroundColor Cyan
for ($i = 0; $i -lt 30; $i++) {
  try {
    $res = Invoke-WebRequest -Uri "http://127.0.0.1:8000/health" -UseBasicParsing -TimeoutSec 2
    if ($res.StatusCode -eq 200) {
      Write-Host "MNG ERP aktif di http://127.0.0.1:8000" -ForegroundColor Green
      exit 0
    }
  } catch {
    Start-Sleep -Seconds 2
  }
}

Write-Warning "API belum merespons dalam 60 detik. Cek log: docker compose logs -f api"
