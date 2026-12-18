#Requires -Version 5.1
<#
.SYNOPSIS
  Uninstall XJCLOCK: remove auto-start, PATH entry and installed files.

.PARAMETER InstallDir
  Installed folder to remove. Default: %LOCALAPPDATA%\Programs\XJCLOCK

.PARAMETER ProfilePath
  Only clean this profile file instead of the current user's profiles.

.PARAMETER KeepFiles
  Remove auto-start and PATH entry but keep the installed files.
#>
[CmdletBinding()]
param(
    [string]$InstallDir,
    [string[]]$ProfilePath,
    [switch]$KeepFiles
)

$ErrorActionPreference = 'Stop'

if (-not $InstallDir) {
    $InstallDir = Join-Path $env:LOCALAPPDATA 'Programs\XJCLOCK'
}
$InstallDir = [System.IO.Path]::GetFullPath($InstallDir)

$profiles = @()
if ($ProfilePath) {
    $profiles = @($ProfilePath)
}
else {
    $profiles = @($PROFILE.CurrentUserCurrentHost, $PROFILE.CurrentUserAllHosts) |
        Where-Object { $_ } |
        Select-Object -Unique
    if ($env:OS -eq 'Windows_NT') {
        $docs = [Environment]::GetFolderPath('MyDocuments')
        if ($docs) {
            $legacyProfile = Join-Path (Join-Path $docs 'WindowsPowerShell') 'Microsoft.PowerShell_profile.ps1'
            if ($legacyProfile -notin $profiles) {
                $profiles += $legacyProfile
            }
        }
    }
}

$pattern = '(?s)\r?\n?# >>> XJCLOCK auto-start >>>.*?# <<< XJCLOCK auto-start <<<'
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
foreach ($p in $profiles) {
    if (-not (Test-Path -LiteralPath $p)) {
        continue
    }
    $existing = [System.IO.File]::ReadAllText($p, [System.Text.Encoding]::UTF8)
    if ($existing -notmatch $pattern) {
        continue
    }
    $updated = [regex]::Replace($existing, $pattern, '')
    $updated = $updated.TrimEnd("`r", "`n")
    if ($updated.Length -gt 0) {
        $updated += "`r`n"
    }
    [System.IO.File]::WriteAllText($p, $updated, $utf8NoBom)
    Write-Host "Removed auto-start from: $p"
}

$userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
if ($userPath) {
    $normalized = $InstallDir.TrimEnd('\')
    $kept = @()
    $removed = $false
    foreach ($entry in ($userPath -split ';')) {
        if ($entry -eq '') {
            continue
        }
        if ($entry.TrimEnd('\') -ieq $normalized) {
            $removed = $true
            continue
        }
        $kept += $entry
    }
    if ($removed) {
        [Environment]::SetEnvironmentVariable('Path', ($kept -join ';'), 'User')
        Write-Host "Removed from user PATH: $InstallDir"
    }
}

if (-not $KeepFiles -and (Test-Path -LiteralPath $InstallDir -PathType Container)) {
    $hasFiles = (Test-Path -LiteralPath (Join-Path $InstallDir 'XJCLOCK.py')) -and
                (Test-Path -LiteralPath (Join-Path $InstallDir 'XJCLOCK.cmd'))
    if ($hasFiles) {
        Remove-Item -LiteralPath $InstallDir -Recurse -Force
        Write-Host "Removed install directory: $InstallDir"
    }
    else {
        Write-Warning "Skipped removing $InstallDir (XJCLOCK files were not found there)."
    }
}

Write-Host 'XJCLOCK uninstalled. Open a new terminal for the PATH change to take effect.'
