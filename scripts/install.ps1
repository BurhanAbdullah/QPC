<#
.SYNOPSIS
  QPC installer for Windows.
.EXAMPLE
  irm https://burhanabdullah.github.io/QPC/install.ps1 | iex
  .\install.ps1 -Version 0.2.0
  .\install.ps1 -Wheel .\qpc-0.2.0-py3-none-any.whl
  .\install.ps1 -Uninstall
.DESCRIPTION
  Makes a private virtual environment, installs the QPC wheel into it and adds it to
  your user PATH. It needs no administrator rights.
#>
[CmdletBinding()]
param(
    [string]$Version = "",
    [string]$Wheel = "",
    [switch]$Uninstall
)

$ErrorActionPreference = "Stop"
$Repo = "BurhanAbdullah/QPC"
$BaseUrl = if ($env:QPC_BASE_URL) { $env:QPC_BASE_URL } else { "https://github.com/$Repo/releases" }
$QpcHome = if ($env:QPC_HOME) { $env:QPC_HOME } else { Join-Path $env:LOCALAPPDATA "qpc" }
$ScriptsDir = Join-Path $QpcHome "venv\Scripts"

# Use throw, not exit. "exit" would close the terminal when run through "irm | iex".
function Fail([string]$Message) {
    throw "qpc-install: $Message"
}

function Remove-FromUserPath([string]$Dir) {
    $current = [Environment]::GetEnvironmentVariable("Path", "User")
    if (-not $current) { return }
    $kept = $current.Split(";") | Where-Object { $_ -and ($_.TrimEnd("\") -ne $Dir.TrimEnd("\")) }
    [Environment]::SetEnvironmentVariable("Path", ($kept -join ";"), "User")
}

if ($Uninstall) {
    Remove-FromUserPath $ScriptsDir
    if (Test-Path $QpcHome) { Remove-Item -Recurse -Force $QpcHome }
    Write-Host "QPC removed."
    return
}

if ($BaseUrl -notmatch '^https://' -and $BaseUrl -notmatch '^http://(127\.0\.0\.1|localhost)[:/]') {
    Fail "QPC_BASE_URL must use https"
}
if ($Version -and $Version -notmatch '^\d+\.\d+\.\d+([.+-][0-9A-Za-z.+-]+)?$') {
    Fail "version must look like 1.2.3"
}

# Find Python 3.11 or newer. The "py" launcher is the usual way on Windows.
function Find-Python {
    $candidates = @(
        @{ Cmd = "py"; Args = @("-3.13") }, @{ Cmd = "py"; Args = @("-3.12") },
        @{ Cmd = "py"; Args = @("-3.11") }, @{ Cmd = "python3"; Args = @() },
        @{ Cmd = "python"; Args = @() }
    )
    foreach ($c in $candidates) {
        if (-not (Get-Command $c.Cmd -ErrorAction SilentlyContinue)) { continue }
        & $c.Cmd @($c.Args) -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" 2>$null
        if ($LASTEXITCODE -eq 0) { return $c }
    }
    return $null
}

$py = Find-Python
if (-not $py) { Fail "Python 3.11 or newer is required. Get it from https://www.python.org/downloads/" }

$tmp = Join-Path ([IO.Path]::GetTempPath()) ("qpc-install-" + [Guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $tmp | Out-Null
try {
    if (-not $Wheel) {
        $release = if ($Version) { "$BaseUrl/download/v$Version" } else { "$BaseUrl/latest/download" }
        Write-Host "Downloading checksums..."
        $sumsPath = Join-Path $tmp "SHA256SUMS"
        Invoke-WebRequest -UseBasicParsing -Uri "$release/SHA256SUMS" -OutFile $sumsPath
        $line = Get-Content $sumsPath |
            Where-Object { $_ -match '^[0-9a-f]{64}  qpc-[0-9A-Za-z.+]+-py3-none-any\.whl$' } |
            Select-Object -First 1
        if (-not $line) { Fail "no QPC wheel is listed in SHA256SUMS" }
        $expected = $line.Substring(0, 64)
        $name = $line.Substring(66)
        Write-Host "Downloading $name..."
        $Wheel = Join-Path $tmp $name
        Invoke-WebRequest -UseBasicParsing -Uri "$release/$name" -OutFile $Wheel
        $actual = (Get-FileHash -Algorithm SHA256 -Path $Wheel).Hash.ToLowerInvariant()
        if ($actual -ne $expected) {
            Fail "checksum mismatch. Expected $expected but got $actual. Nothing was installed"
        }
        Write-Host "Checksum verified."
    } else {
        if (-not (Test-Path $Wheel -PathType Leaf)) { Fail "wheel not found: $Wheel" }
        if ($Wheel -notlike "*.whl") { Fail "-Wheel must point to a .whl file" }
        $Wheel = (Resolve-Path $Wheel).Path
    }

    Write-Host "Installing into $QpcHome ..."
    $venv = Join-Path $QpcHome "venv"
    $old = "$venv.old"
    if (Test-Path $old) { Remove-Item -Recurse -Force $old }
    if (Test-Path $venv) { Move-Item $venv $old }
    New-Item -ItemType Directory -Force -Path $QpcHome | Out-Null

    $ok = $false
    try {
        & $py.Cmd @($py.Args) -m venv $venv
        if ($LASTEXITCODE -ne 0) { throw "could not create a virtual environment" }
        & (Join-Path $venv "Scripts\python.exe") -m pip install --quiet --disable-pip-version-check --only-binary=:all: $Wheel
        if ($LASTEXITCODE -ne 0) { throw "pip could not install the wheel" }
        $ok = $true
    } catch {
        if (Test-Path $venv) { Remove-Item -Recurse -Force $venv }
        if (Test-Path $old) { Move-Item $old $venv }
        Fail $_.Exception.Message
    }
    if ($ok -and (Test-Path $old)) { Remove-Item -Recurse -Force $old }

    $qpcExe = Join-Path $ScriptsDir "qpc.exe"
    & $qpcExe --version
    if ($LASTEXITCODE -ne 0) { Fail "the installed qpc did not start" }

    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    if (-not $userPath) { $userPath = "" }
    if (-not ($userPath.Split(";") | Where-Object { $_.TrimEnd("\") -eq $ScriptsDir.TrimEnd("\") })) {
        $newPath = if ($userPath) { "$userPath;$ScriptsDir" } else { $ScriptsDir }
        [Environment]::SetEnvironmentVariable("Path", $newPath, "User")
        Write-Host "Added $ScriptsDir to your user PATH. Open a new terminal to use 'qpc'."
    }
    Write-Host "Done. Try: qpc doctor"
} finally {
    Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
}
