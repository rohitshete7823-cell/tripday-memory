# Temporary public link from this computer (no hosting account needed).
# Run:  powershell -ExecutionPolicy Bypass -File .\start-public.ps1
# It starts TripDay on port 8000 and opens a Cloudflare quick tunnel. Share the printed
# https://....trycloudflare.com address followed by /app/ . The link stops working when
# you close this window or the computer sleeps, and it changes every time you run this.
Set-Location $PSScriptRoot

if (-not (Test-Path .env)) {
    # first run: make a private settings file with a long random signing key
    $bytes = New-Object byte[] 48
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    $key = [Convert]::ToBase64String($bytes) -replace '[+/=]', 'x'
    (Get-Content .env.example) -replace '^SECRET_KEY=.*', "SECRET_KEY=$key" | Set-Content .env -Encoding ascii
    Write-Host "Created .env with a new SECRET_KEY (keep this file private)."
}

$server = Start-Process -FilePath ".\.venv\Scripts\python.exe" -PassThru -WindowStyle Minimized `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--port", "8000", "--env-file", ".env", "--proxy-headers", "--forwarded-allow-ips=*"
try {
    Start-Sleep -Seconds 3
    Write-Host "TripDay is running. Look for the https://....trycloudflare.com address below and add /app/ to it."
    & cloudflared tunnel --url http://localhost:8000
}
finally {
    if ($server -and -not $server.HasExited) { Stop-Process -Id $server.Id -Force }
}
