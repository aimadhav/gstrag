param([ValidateRange(15,300)][int]$StartupTimeoutSeconds = 120)
$ErrorActionPreference = 'Stop'
$taskGstRoot = Split-Path -Parent $PSScriptRoot
$taskGstPython = Join-Path $taskGstRoot '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $taskGstPython)) { throw 'Create the Python environment with uv sync --locked first.' }
$taskGstRuntime = Join-Path $taskGstRoot 'data/app/runtime'
New-Item -ItemType Directory -Path $taskGstRuntime -Force | Out-Null
Push-Location $taskGstRoot
try {
    & $taskGstPython -m gst_rag.local_demo --create-demo-accounts
    if ($LASTEXITCODE -ne 0) { throw 'Local account setup failed; existing logins were preserved.' }
    function Test-GstPort([int]$Port) {
        $taskGstSocket = [System.Net.Sockets.TcpClient]::new()
        try { return $taskGstSocket.ConnectAsync('127.0.0.1', $Port).Wait(1000) -and $taskGstSocket.Connected }
        catch { return $false } finally { $taskGstSocket.Dispose() }
    }
    if (-not (Test-GstPort 8000)) {
        $taskGstBackend = Start-Process -FilePath $taskGstPython -ArgumentList @('-m','uvicorn','gst_rag.api:create_app','--factory','--host','127.0.0.1','--port','8000','--no-access-log') -WorkingDirectory $taskGstRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $taskGstRuntime 'backend.stdout.log') -RedirectStandardError (Join-Path $taskGstRuntime 'backend.stderr.log') -PassThru
        $taskGstBackend.Id | Set-Content -LiteralPath (Join-Path $taskGstRuntime 'backend.pid')
    } else {
        $taskGstHealth = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health' -TimeoutSec 3
        $taskGstApi = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/openapi.json' -TimeoutSec 3
        if ($taskGstHealth.status -ne 'ok' -or $taskGstApi.info.title -ne 'Bharat GST review API') { throw 'Port 8000 is occupied by an unrecognised service; it was left running.' }
    }
    if (-not (Test-GstPort 5173)) {
        $taskGstShell = (Get-Process -Id $PID).Path
        $taskGstFrontendScript = Join-Path $PSScriptRoot 'frontend.ps1'
        $taskGstFrontend = Start-Process -FilePath $taskGstShell -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',('"' + $taskGstFrontendScript + '"'),'-Action','dev') -WorkingDirectory $taskGstRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $taskGstRuntime 'frontend.stdout.log') -RedirectStandardError (Join-Path $taskGstRuntime 'frontend.stderr.log') -PassThru
        $taskGstFrontend.Id | Set-Content -LiteralPath (Join-Path $taskGstRuntime 'frontend.pid')
    }
    $taskGstReady = $false
    $taskGstStartupClock = [System.Diagnostics.Stopwatch]::StartNew()
    while ($taskGstStartupClock.Elapsed.TotalSeconds -lt $StartupTimeoutSeconds) {
        try {
            $taskGstHealth = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health' -TimeoutSec 1
            $taskGstPage = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:5173/' -TimeoutSec 1
            if ($taskGstHealth.status -eq 'ok' -and $taskGstPage.Content -match 'Bharat\s*GST') { $taskGstReady = $true; break }
        } catch { }
        Start-Sleep -Milliseconds 500
    }
    if (-not $taskGstReady) { throw ('Servers did not become ready. Inspect logs in ' + $taskGstRuntime + '; occupied ports were left untouched.') }
    Write-Output 'Bharat GST is ready: http://127.0.0.1:5173/ (frontend), http://127.0.0.1:8000/docs (API).'
    Write-Output ('Local login details: ' + (Join-Path $taskGstRoot 'data/app/local-logins.json'))
    Write-Output ('Startup logs: ' + $taskGstRuntime)
} finally { Pop-Location }
