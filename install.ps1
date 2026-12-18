#Requires -Version 5.1
<#
.SYNOPSIS
  Install XJCLOCK as a global command, optionally auto-starting in PowerShell.

.DESCRIPTION
  Copies XJCLOCK.py and XJCLOCK.cmd to a per-user install folder, adds that folder
  to the user PATH, and with -AutoStart adds a guarded block to the PowerShell
  profile(s) so the clock opens whenever an interactive console starts.

.PARAMETER AutoStart
  Enable auto-start in the PowerShell profile(s).

.PARAMETER NoPath
  Do not modify the user PATH.

.PARAMETER InstallDir
  Target install folder. Default: %LOCALAPPDATA%\Programs\XJCLOCK

.PARAMETER ProfilePath
  Only update this profile file for -AutoStart. Default: the current host's
  PowerShell profile, plus the Windows PowerShell 5.1 profile on Windows.
#>
[CmdletBinding()]
param(
    [switch]$AutoStart,
    [switch]$NoPath,
    [string]$InstallDir,
    [string[]]$ProfilePath
)

$ErrorActionPreference = 'Stop'

if (-not $InstallDir) {
    $InstallDir = Join-Path $env:LOCALAPPDATA 'Programs\XJCLOCK'
}
$InstallDir = [System.IO.Path]::GetFullPath($InstallDir)

$profilePaths = @()
if ($ProfilePath) {
    $profilePaths = @($ProfilePath)
}
else {
    $profilePaths = @($PROFILE.CurrentUserCurrentHost)
    if ($env:OS -eq 'Windows_NT') {
        $docs = [Environment]::GetFolderPath('MyDocuments')
        if ($docs) {
            $legacyProfile = Join-Path (Join-Path $docs 'WindowsPowerShell') 'Microsoft.PowerShell_profile.ps1'
            if ($legacyProfile -notin $profilePaths) {
                $profilePaths += $legacyProfile
            }
        }
    }
}

$sourceDir = $PSScriptRoot
foreach ($name in @('XJCLOCK.py', 'XJCLOCK.cmd')) {
    $src = Join-Path $sourceDir $name
    if (-not (Test-Path -LiteralPath $src -PathType Leaf)) {
        throw "Missing $name next to install.ps1"
    }
}

New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
foreach ($name in @('XJCLOCK.py', 'XJCLOCK.cmd')) {
    Copy-Item -LiteralPath (Join-Path $sourceDir $name) -Destination (Join-Path $InstallDir $name) -Force
}
Write-Host "Installed XJCLOCK to: $InstallDir"

if (-not $NoPath) {
    $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
    $entries = @()
    if ($userPath) {
        $entries = @($userPath -split ';' | Where-Object { $_ -ne '' })
    }
    $normalized = $InstallDir.TrimEnd('\')
    $found = $false
    foreach ($entry in $entries) {
        if ($entry.TrimEnd('\') -ieq $normalized) {
            $found = $true
            break
        }
    }
    if (-not $found) {
        $newPath = (@($entries) + $normalized) -join ';'
        [Environment]::SetEnvironmentVariable('Path', $newPath, 'User')
        Write-Host "Added to user PATH: $InstallDir"
    }
    else {
        Write-Host "Already on user PATH: $InstallDir"
    }

    # Make the command usable in this process too (new terminals read the registry PATH).
    $processEntries = @($env:Path -split ';')
    $inProcess = $false
    foreach ($entry in $processEntries) {
        if ($entry.TrimEnd('\') -ieq $normalized) {
            $inProcess = $true
            break
        }
    }
    if (-not $inProcess) {
        $env:Path = $normalized + ';' + $env:Path
    }
}

if ($AutoStart) {
    $cmdPath = (Join-Path $InstallDir 'XJCLOCK.cmd').Replace("'", "''")
    $block = @'
# >>> XJCLOCK auto-start >>>
# Shows XJCLOCK once on the first prompt of a new interactive PowerShell console.
# The clock runs after the profile has finished loading, so it does not slow
# down PowerShell startup or trigger the "profile took too long" warning.
# Skip it for one session with: pwsh -NoProfile  (or set XJCLOCK_NO_AUTOSTART=1).
if ($Host.Name -eq 'ConsoleHost' -and -not [Console]::IsInputRedirected -and -not [Console]::IsOutputRedirected -and -not $env:XJCLOCK_NO_AUTOSTART) {
    $__xjclockCmdPath = '__CMD_PATH__'
    if (Test-Path -LiteralPath $__xjclockCmdPath) {
        if (-not (Test-Path variable:global:__xjclockOriginalPrompt)) {
            $global:__xjclockOriginalPrompt = $null
            $__xjclockExistingPrompt = Get-Command prompt -CommandType Function -ErrorAction SilentlyContinue
            if ($__xjclockExistingPrompt) {
                $global:__xjclockOriginalPrompt = $__xjclockExistingPrompt.ScriptBlock
            }
            Remove-Variable __xjclockExistingPrompt -ErrorAction SilentlyContinue
        }
        $global:__xjclockCommand = $__xjclockCmdPath
        $global:__xjclockPending = $true
        function global:prompt {
            if ($global:__xjclockPending) {
                $global:__xjclockPending = $false
                $__xjclockLaunch = $global:__xjclockCommand
                if ($__xjclockLaunch -and (Test-Path -LiteralPath $__xjclockLaunch)) {
                    # Start-Process -NoNewWindow lets XJCLOCK draw directly to this
                    # console instead of being captured as prompt-function output.
                    Start-Process -FilePath $__xjclockLaunch -NoNewWindow -Wait -ErrorAction SilentlyContinue
                }
            }
            if ($global:__xjclockOriginalPrompt) {
                return (& $global:__xjclockOriginalPrompt)
            }
            return "PS $($ExecutionContext.SessionState.Path.CurrentLocation)$('>' * ($nestedPromptLevel + 1)) "
        }
        Remove-Variable __xjclockCmdPath -ErrorAction SilentlyContinue
    }
}
# <<< XJCLOCK auto-start <<<
'@
    $block = $block.Replace('__CMD_PATH__', $cmdPath)
    $block = $block.TrimEnd() -replace "`r?`n", "`r`n"

    $pattern = '(?s)# >>> XJCLOCK auto-start >>>.*?# <<< XJCLOCK auto-start <<<'
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    $utf8Strict = New-Object System.Text.UTF8Encoding($false, $true)

    foreach ($targetProfile in $profilePaths) {
        $profileDir = Split-Path -Parent $targetProfile
        if ($profileDir -and -not (Test-Path -LiteralPath $profileDir)) {
            New-Item -ItemType Directory -Force -Path $profileDir | Out-Null
        }

        $existing = ''
        $writeEncoding = $utf8NoBom
        if (Test-Path -LiteralPath $targetProfile) {
            try {
                $existing = $utf8Strict.GetString([System.IO.File]::ReadAllBytes($targetProfile))
            }
            catch {
                $existing = [System.IO.File]::ReadAllText($targetProfile, [System.Text.Encoding]::Default)
                $writeEncoding = [System.Text.Encoding]::Default
            }
        }

        $match = [regex]::Match($existing, $pattern)
        if ($match.Success) {
            $updated = $existing.Replace($match.Value, $block)
        }
        else {
            $updated = $existing
            if ($updated.Length -gt 0) {
                if (-not $updated.EndsWith("`n")) {
                    $updated += "`r`n"
                }
                if (-not $updated.EndsWith("`r`n`r`n")) {
                    $updated += "`r`n"
                }
            }
            $updated += $block + "`r`n"
        }

        [System.IO.File]::WriteAllText($targetProfile, $updated, $writeEncoding)
        Write-Host "PowerShell auto-start enabled in: $targetProfile"
    }
}

Write-Host ''
Write-Host 'Done. Open a new PowerShell / cmd window and run:'
Write-Host '    XJCLOCK --HELP'
if ($AutoStart) {
    Write-Host 'The clock will also start automatically in new interactive PowerShell windows.'
}
