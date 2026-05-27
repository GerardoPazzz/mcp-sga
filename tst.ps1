# MCP Server + Inspector launcher
# Usage: .\tst.ps1

$ErrorActionPreference = "Continue"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$LogsDir = Join-Path $ScriptDir "logs"

if (-not (Test-Path $LogsDir)) {
    New-Item -ItemType Directory -Path $LogsDir -Force | Out-Null
    Write-Host "Created logs directory: $LogsDir" -ForegroundColor Cyan
}

Write-Host "Starting MCP Inspector (which includes the MCP Server)..." -ForegroundColor Cyan

$InspectorProcess = Start-Process -FilePath "cmd.exe" -ArgumentList "/c", "npx @modelcontextprotocol/inspector python __main__.py" -WorkingDirectory $ScriptDir -NoNewWindow -PassThru -RedirectStandardOutput "$LogsDir\inspector_out.log" -RedirectStandardError "$LogsDir\inspector_err.log"

if ($InspectorProcess) {
    Write-Host ""
    Write-Host "============================================" -ForegroundColor Green
    Write-Host "Inspector PID:  $($InspectorProcess.Id)" -ForegroundColor Yellow
    Write-Host "Inspector URL: http://localhost:6274" -ForegroundColor Yellow
    Write-Host "Logs: $LogsDir" -ForegroundColor Yellow
    Write-Host "============================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "The Inspector spawns its own MCP Server internally." -ForegroundColor Magenta
    Write-Host "Press Ctrl+C to stop the Inspector" -ForegroundColor Magenta
    Write-Host ""

    try {
        $null = $InspectorProcess.WaitForExit()
    }
    finally {
        Write-Host "Stopping Inspector..." -ForegroundColor Cyan
        if ($InspectorProcess -and !$InspectorProcess.HasExited) {
            Stop-Process -Id $InspectorProcess.Id -Force -ErrorAction SilentlyContinue
        }
        Write-Host "Done" -ForegroundColor Green
    }
} else {
    Write-Host "Failed to start Inspector. Check $LogsDir\inspector_err.log" -ForegroundColor Red
    Get-Content "$LogsDir\inspector_err.log" -ErrorAction SilentlyContinue | Select-Object -First 10
}