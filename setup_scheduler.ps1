param([switch]$EnableEmail)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = (Get-Command python -ErrorAction Stop).Source
$arguments = '"' + (Join-Path $PSScriptRoot 'scheduler.py') + '" --workbook "' + (Join-Path $PSScriptRoot 'projects\SL-001\budget_test_copy.xlsx') + '" --state "' + (Join-Path $PSScriptRoot 'projects\SL-001\notification_history.json') + '"'
if ($EnableEmail) { $arguments += ' --email' }
$action = New-ScheduledTaskAction -Execute $python -Argument $arguments -WorkingDirectory $PSScriptRoot
$trigger = New-ScheduledTaskTrigger -Daily -At 9am
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'ProjectMate-SL001-Monitor' -Action $action -Trigger $trigger -Settings $settings -Description 'ProjectMate daily risk check' -Force
