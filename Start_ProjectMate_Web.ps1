$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$exe = "$HOME\Downloads\llama-b12359-bin-win-cpu-x64\llama-server.exe"
$model = Join-Path $PSScriptRoot 'projectmate-v2-q4_k_m.gguf'
$servers = @(Get-Process llama-server -ErrorAction SilentlyContinue)
if ($servers.Count -gt 1) { throw 'Multiple llama-server processes detected. Inspect them before starting.' }
if ($servers.Count -eq 0) {
    if (Get-NetTCPConnection -LocalPort 8080 -State Listen -ErrorAction SilentlyContinue) { throw 'Port 8080 is already occupied.' }
    if (!(Test-Path $exe) -or !(Test-Path $model)) { throw 'Server executable or model missing.' }
    $env:LLAMA_ARG_CHAT_TEMPLATE_KWARGS = '{"enable_thinking":false}'
    Start-Process -FilePath $exe -ArgumentList '-m ".\projectmate-v2-q4_k_m.gguf" --host 127.0.0.1 --port 8080 -c 2048 -t 4 -tb 4 -b 256 -ub 128 --jinja --parallel 1' -WorkingDirectory $PSScriptRoot
}
$ready = $false
for ($i=0; $i -lt 120; $i++) {
    try { if ((Invoke-RestMethod 'http://127.0.0.1:8080/health' -TimeoutSec 2).status -eq 'ok') { $ready=$true; break } } catch {}
    Start-Sleep -Seconds 2
}
if (!$ready) { throw 'Model server did not become ready.' }
$ids = (Invoke-RestMethod 'http://127.0.0.1:8080/v1/models').data.id
if (!($ids | Where-Object { $_ -match '(^|[\\/])projectmate-v2-q4_k_m\.gguf$' })) { throw 'Unexpected model on port 8080.' }
if (Get-NetTCPConnection -LocalPort 8512 -State Listen -ErrorAction SilentlyContinue) { throw 'Web server already running on port 8512.' }
$secure = Read-Host 'Manager password (blank for read-only)' -AsSecureString
try {
    $env:PROJECTMATE_MANAGER_PASSWORD = [System.Net.NetworkCredential]::new('', $secure).Password
    python -m uvicorn pm_web:app --host 127.0.0.1 --port 8512
} finally { Remove-Item Env:PROJECTMATE_MANAGER_PASSWORD -ErrorAction SilentlyContinue }
