param(
    [string]$BindHost = "127.0.0.1",
    [int]$Port = 8765,
    [switch]$OpenBrowser
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

Write-Host "Starting AI Video Studio on http://$BindHost`:$Port ..." -ForegroundColor Cyan
if ($OpenBrowser) {
    Start-Process "http://$BindHost`:$Port"
}
uv run uvicorn ai_video_studio.api.server:app --host $BindHost --port $Port
