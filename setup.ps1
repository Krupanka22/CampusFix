Set-Location $PSScriptRoot
$python = Get-Command python -ErrorAction SilentlyContinue
if (!$python) { throw 'Install Python 3.10+ from python.org with Add Python to PATH enabled.' }
& python scripts/launcher.py setup
exit $LASTEXITCODE
