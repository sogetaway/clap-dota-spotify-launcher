param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$LauncherArgs
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$python = $null
$pythonPrefix = @()

if (Get-Command py -ErrorAction SilentlyContinue) {
    $python = "py"
    $pythonPrefix = @("-3")
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $python = "python"
} elseif (Get-Command python3 -ErrorAction SilentlyContinue) {
    $python = "python3"
} else {
    $localPython = Join-Path $env:LOCALAPPDATA "Programs\Python\Python313\python.exe"
    if (Test-Path $localPython) {
        $python = $localPython
    }
}

if (-not $python) {
    Write-Host "Python is not installed or is not in PATH."
    Write-Host "Install Python 3 from https://www.python.org/downloads/ and enable 'Add python.exe to PATH'."
    exit 1
}

& $python @pythonPrefix -c "import numpy, sounddevice" *> $null
if ($LASTEXITCODE -ne 0) {
    & $python @pythonPrefix -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
}

& $python @pythonPrefix -u clap_dota_spotify.py @LauncherArgs
exit $LASTEXITCODE
