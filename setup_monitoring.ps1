param(
    [string]$Owner = 'owner@example.com',
    [string]$DailyTime = '09:00'
)

$ErrorActionPreference = 'Stop'
$taskName = 'HireFlow AI - Application Monitoring'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$worker = Join-Path $PSScriptRoot 'run_monitoring.py'

if (-not (Test-Path -LiteralPath $python -PathType Leaf) -or
    -not (Test-Path -LiteralPath $worker -PathType Leaf)) {
    throw 'Python environment or monitoring worker was not found in this project.'
}
if ($Owner -notmatch '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$') {
    throw 'Enter a valid recruiter email address.'
}

# Do not replace or modify an existing task, even if it has the same name.
$existing = @(Get-ScheduledTask | Where-Object { $_.TaskName -eq $taskName })
if ($existing.Count -gt 0) {
    Write-Host 'A task with this name already exists. No changes were made.'
    $existing | Select-Object TaskName, TaskPath, State | Format-Table
    return
}

$action = New-ScheduledTaskAction -Execute $python `
    -Argument ('"{0}" --owner "{1}"' -f $worker, $Owner) `
    -WorkingDirectory $PSScriptRoot
$trigger = New-ScheduledTaskTrigger -Daily -At $DailyTime
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
$currentUser = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal = New-ScheduledTaskPrincipal -UserId $currentUser `
    -LogonType Interactive -RunLevel Limited

Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger `
    -Settings $settings -Principal $principal `
    -Description 'Daily local HireFlow application review check.' | Out-Null
Write-Host 'Monitoring task registered. It runs while this Windows user is signed in.'
Get-ScheduledTaskInfo -TaskName $taskName | Select-Object LastRunTime, NextRunTime, LastTaskResult | Format-List
