<#
.SYNOPSIS
  One-time Windows setup for the analyze-shorts skill (vendored claude-video /watch v0.3.2).

.DESCRIPTION
  1. Checks for Python 3.10+, FFmpeg, yt-dlp and Deno, and installs only the missing ones with winget
     (system-wide, so it asks you first), plus Pillow for contact sheets.
  2. Opens the private config file so you can paste your free Gemini API key (used for audio analysis).
  3. Sets defaults: local engine, balanced frames, no speech-to-text fallback (no WhisperX).

  Run in PowerShell:
    powershell -ExecutionPolicy Bypass -File <path-to-skill>\scripts\setup-windows.ps1
#>
$ErrorActionPreference = 'Continue'
function Test-Cmd([string]$Name) {
    return [bool](Get-Command $Name -ErrorAction SilentlyContinue)
}

function Update-SessionPath {
    # Pick up PATH changes made by winget without reopening PowerShell.
    $machine = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $user = [Environment]::GetEnvironmentVariable('Path', 'User')
    $env:Path = "$machine;$user"
}

function Find-Python {
    # Returns @(exe, extra args...) for a working Python 3.10+, or nothing.
    # Skips the Microsoft Store "python" alias, which only opens the Store.
    $candidates = @(@('py', '-3'), @('python'), @('python3'))
    foreach ($c in $candidates) {
        $exe = $c[0]
        $pre = @($c | Select-Object -Skip 1)
        $cmd = Get-Command $exe -ErrorAction SilentlyContinue
        if (-not $cmd) { continue }
        if ($cmd.Source -like '*\WindowsApps\*') { continue }
        try {
            $ok = & $exe @pre -c "import sys; print(int(sys.version_info >= (3, 10)))" 2>$null
            if ("$ok".Trim() -eq '1') { return @($exe) + $pre }
        } catch { }
    }
    return
}

$Setup = Join-Path $PSScriptRoot '..\vendor\claude-video\scripts\setup.py'
$EnvFile = Join-Path $HOME '.config\watch\.env'

Write-Host "`n=== Step 1/3: checking programs ===" -ForegroundColor Cyan
if (-not (Test-Cmd 'winget')) {
    Write-Host "winget was not found. Install 'App Installer' from the Microsoft Store, then rerun this script." -ForegroundColor Red
    exit 1
}

$missing = @()
if (-not (Find-Python)) { $missing += 'Python.Python.3.12' }
if (-not ((Test-Cmd 'ffmpeg') -and (Test-Cmd 'ffprobe'))) { $missing += 'Gyan.FFmpeg' }
if (-not (Test-Cmd 'yt-dlp')) { $missing += 'yt-dlp.yt-dlp' }
if (-not (Test-Cmd 'deno')) { $missing += 'DenoLand.Deno' }

if ($missing.Count -eq 0) {
    Write-Host "All programs are already installed." -ForegroundColor Green
} else {
    Write-Host "These will be installed system-wide with winget:" -ForegroundColor Yellow
    $missing | ForEach-Object { Write-Host "  - $_" }
    $answer = Read-Host "Install them now? (y/N)"
    if ($answer -notmatch '^(y|yes)$') {
        Write-Host "Stopped. Nothing was installed." -ForegroundColor Yellow
        exit 1
    }
    foreach ($id in $missing) {
        Write-Host "`nInstalling $id ..." -ForegroundColor Cyan
        winget install --id $id --exact --source winget
        if ($LASTEXITCODE -ne 0) { Write-Warning "winget exit code $LASTEXITCODE for $id." }
    }
    Update-SessionPath
}

$py = @(Find-Python)
$stillMissing = @()
if ($py.Count -eq 0) { $stillMissing += 'Python 3.10+' }
foreach ($name in 'ffmpeg', 'ffprobe', 'yt-dlp', 'deno') { if (-not (Test-Cmd $name)) { $stillMissing += $name } }
if ($stillMissing.Count -gt 0) {
    Write-Host "`nStill not found: $($stillMissing -join ', ')" -ForegroundColor Red
    Write-Host "Close this PowerShell window, open a new one, and run this script again." -ForegroundColor Yellow
    exit 1
}
$pyExe = $py[0]; $pyPre = @($py | Select-Object -Skip 1)
Write-Host ("Python: " + (& $pyExe @pyPre --version))
Write-Host ("yt-dlp: " + (yt-dlp --version))
Write-Host "Installing Pillow (for contact sheets) into this Python ..."
& $pyExe @pyPre -m pip install --quiet --upgrade pillow
if ($LASTEXITCODE -ne 0) { Write-Warning "pip could not install Pillow. Run: python -m pip install pillow" }

Write-Host "`n=== Step 2/3: Gemini API key (for audio analysis) ===" -ForegroundColor Cyan
& $pyExe @pyPre $Setup --engine gemini
if ($LASTEXITCODE -eq 3) {
    Write-Host "1. Get a free key: https://aistudio.google.com/apikey" -ForegroundColor Yellow
    Write-Host "2. Notepad will open $EnvFile" -ForegroundColor Yellow
    Write-Host "3. Paste the key right after GEMINI_API_KEY= (no spaces, no quotes), save, close Notepad." -ForegroundColor Yellow
    Write-Host "   Do not paste the key into the Claude chat." -ForegroundColor Yellow
    Start-Process notepad.exe -ArgumentList "`"$EnvFile`""
    Read-Host "Press Enter here after you have saved the file"
    & $pyExe @pyPre $Setup --engine gemini
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "Gemini is not ready yet. Frames will still work; rerun this script after adding the key."
    }
}

Write-Host "`n=== Step 3/3: defaults ===" -ForegroundColor Cyan
& $pyExe @pyPre $Setup --engine local --backend none --detail balanced

$status = (& $pyExe @pyPre $Setup --json) | Out-String | ConvertFrom-Json
Write-Host "`n=== Result ===" -ForegroundColor Cyan
Write-Host ("Frames + captions ready : " + $status.can_proceed)
Write-Host ("Gemini key saved        : " + $status.gemini_key_present)
Write-Host ("Missing programs        : " + (($status.missing_binaries) -join ', '))
Write-Host "`nSetup finished. Back in Claude Code, ask it to analyse your list of Shorts." -ForegroundColor Green
