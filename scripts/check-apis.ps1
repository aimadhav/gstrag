param([switch]$Offline, [switch]$FullPinecone)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $python)) { throw 'Project .venv is missing.' }
$options = @()
if ($Offline) { $options += '--offline' }
if ($FullPinecone) { $options += '--full-pinecone' }
& $python -u (Join-Path $PSScriptRoot 'check_apis.py') @options
exit $LASTEXITCODE
