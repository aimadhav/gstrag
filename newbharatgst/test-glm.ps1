param([int]$MaxSeconds = 120)
$ErrorActionPreference = 'Stop'
$taskGstRoot = Split-Path -Parent $PSScriptRoot
Push-Location $taskGstRoot
try {
    if (-not $env:INDIEROUTER_API_KEY) {
        $taskGstKeyLine = Get-Content -LiteralPath '.env' | Where-Object { $_ -match '^\s*INDIEROUTER_API_KEY\s*=' } | Select-Object -First 1
        if (-not $taskGstKeyLine) { throw 'INDIEROUTER_API_KEY is missing from the local .env.' }
        $env:INDIEROUTER_API_KEY = ($taskGstKeyLine -split '=',2)[1].Trim().Trim('"').Trim("'")
    }
    if (-not (Test-Path -LiteralPath 'tmp/glm-request.json')) { throw 'Run the offline export_glm_request.py script first.' }
    curl.exe 'https://api.indierouter.ai/v1/chat/completions' `
      --request POST `
      --header "Authorization: Bearer $env:INDIEROUTER_API_KEY" `
      --header 'Content-Type: application/json' `
      --data-binary '@tmp/glm-request.json' `
      --connect-timeout 5 `
      --max-time $MaxSeconds `
      --dump-header 'tmp/glm-response.headers' `
      --output 'tmp/glm-response.json' `
      --write-out '\nHTTP=%{http_code} DNS=%{time_namelookup}s CONNECT=%{time_connect}s TLS=%{time_appconnect}s FIRST_BYTE=%{time_starttransfer}s TOTAL=%{time_total}s\n'
    $taskGstCurlExit = $LASTEXITCODE
    Write-Output ('curl exit code ' + $taskGstCurlExit)
    if (Test-Path -LiteralPath 'tmp/glm-response.json') {
        try { $taskGstResponse = Get-Content -LiteralPath 'tmp/glm-response.json' -Raw -Encoding UTF8 | ConvertFrom-Json }
        catch { Write-Output 'Response was not valid JSON. Inspect tmp/glm-response.json.'; return }
        if ($taskGstResponse.error) {
            $taskGstResponse.error | ConvertTo-Json -Depth 8
            return
        }
        if (-not $taskGstResponse.choices) { Write-Output 'No response choices were returned.'; return }
        $taskGstChoice = $taskGstResponse.choices[0]
        Write-Output ('Finish reason ' + $taskGstChoice.finish_reason)
        Write-Output ('Prompt tokens ' + $taskGstResponse.usage.prompt_tokens)
        Write-Output ('Completion tokens ' + $taskGstResponse.usage.completion_tokens)
        Write-Output ('Reasoning tokens ' + $taskGstResponse.usage.completion_tokens_details.reasoning_tokens)
        $taskGstVisible = $taskGstChoice.message.content
        if ($null -ne $taskGstVisible) {
            $taskGstAnswerPath = Join-Path $taskGstRoot 'tmp/glm-answer.json'
            [System.IO.File]::WriteAllText($taskGstAnswerPath, [string]$taskGstVisible, [System.Text.UTF8Encoding]::new($false))
            Write-Output ('Final answer saved to ' + $taskGstAnswerPath)
            Write-Output ([string]$taskGstVisible)
        } else { Write-Output 'No final answer content was returned.' }
        Write-Output 'Raw response retained in tmp/glm-response.json. Reasoning content is omitted from console output.'
    }
} finally { Pop-Location }
