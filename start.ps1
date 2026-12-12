Set-Location $PSScriptRoot
if (!(Get-Command python -ErrorAction SilentlyContinue)) { throw 'Install Python 3.10+ from python.org and enable Add Python to PATH.' }
& python scripts/launcher.py start
exit $LASTEXITCODE
