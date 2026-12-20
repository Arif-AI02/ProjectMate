$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
Add-Content -LiteralPath (Join-Path $PSScriptRoot 'scheduler.log') -Value "$(Get-Date -Format s) Scheduled execution started."
try {
    $config = Get-Content -LiteralPath (Join-Path $env:LOCALAPPDATA 'ProjectMate\smtp.json') -Raw | ConvertFrom-Json
    $secret = ConvertTo-SecureString $config.encrypted_password
    $env:PM_SMTP_HOST = $config.host
    $env:PM_SMTP_PORT = $config.port
    $env:PM_SMTP_USER = $config.user
    $env:PM_EMAIL_TO = $config.recipient
    $env:PM_SMTP_PASSWORD = ([System.Net.NetworkCredential]::new('', $secret)).Password
    $secret.Dispose()
    $python = (Get-Content -LiteralPath (Join-Path $env:LOCALAPPDATA 'ProjectMate\python.txt') -Raw).Trim()
    & $python (Join-Path $PSScriptRoot 'scheduler.py') --workbook (Join-Path $PSScriptRoot 'projects\SL-001\budget_test_copy.xlsx') --state (Join-Path $PSScriptRoot 'projects\SL-001\notification_history.json') --email
    $result = $LASTEXITCODE
    Add-Content -LiteralPath (Join-Path $PSScriptRoot 'scheduler.log') -Value "$(Get-Date -Format s) Scheduled execution finished. Exit code: $result"
    exit $result
} catch {
    Add-Content -LiteralPath (Join-Path $PSScriptRoot 'scheduler.log') -Value "$(Get-Date -Format s) ERROR Scheduled email wrapper failed; check local credentials and Python path."
    exit 1
} finally {
    Remove-Item Env:PM_SMTP_PASSWORD -ErrorAction SilentlyContinue
}

