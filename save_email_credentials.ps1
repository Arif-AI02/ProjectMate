$ErrorActionPreference = 'Stop'
$dir = Join-Path $env:LOCALAPPDATA 'ProjectMate'
New-Item -ItemType Directory -Path $dir -Force | Out-Null
foreach ($name in @('PM_SMTP_HOST','PM_SMTP_USER','PM_SMTP_PASSWORD','PM_EMAIL_TO')) {
    if (-not [Environment]::GetEnvironmentVariable($name)) { throw "Missing $name in current session" }
}
$secret = ConvertTo-SecureString $env:PM_SMTP_PASSWORD -AsPlainText -Force
$config = @{ host=$env:PM_SMTP_HOST; port=$env:PM_SMTP_PORT; user=$env:PM_SMTP_USER; recipient=$env:PM_EMAIL_TO; encrypted_password=($secret | ConvertFrom-SecureString) }
$config | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $dir 'smtp.json') -Encoding UTF8
$secret.Dispose()
Write-Host 'Encrypted email configuration saved for current Windows user.'
