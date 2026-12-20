$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$dir = Join-Path $env:LOCALAPPDATA 'ProjectMate'
if (-not (Test-Path (Join-Path $dir 'smtp.json'))) { throw 'Save encrypted credentials first.' }
$python = (& python -c 'import sys; print(sys.executable)')
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $python)) { throw 'Python executable not found.' }
Set-Content -LiteralPath (Join-Path $dir 'python.txt') -Value $python -Encoding UTF8
$ps = Join-Path $PSHOME 'powershell.exe'
if (-not (Test-Path $ps)) { $ps = Join-Path $PSHOME 'pwsh.exe' }
if (-not (Test-Path $ps)) { throw 'PowerShell executable not found.' }
$arguments = '-NoProfile -NonInteractive -ExecutionPolicy Bypass -File "' + (Join-Path $PSScriptRoot 'run_scheduled_email.ps1') + '"'
$action = New-ScheduledTaskAction -Execute $ps -Argument $arguments -WorkingDirectory $PSScriptRoot
$trigger = New-ScheduledTaskTrigger -Daily -At 9am
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -WakeToRun -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 5) -ExecutionTimeLimit (New-TimeSpan -Minutes 10)
$user = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName 'ProjectMate-SL001-Monitor' -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Description 'ProjectMate daily monitoring with email' -Force

