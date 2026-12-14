param([int]$Port = 8765)
$ErrorActionPreference = 'Stop'
$pidPath = Join-Path $PSScriptRoot "data\server-$Port.pid"
if (-not (Test-Path -LiteralPath $pidPath)) { Write-Output 'Không có gateway do start.ps1 khởi chạy.'; exit 0 }
$gatewayPid = [int](Get-Content -LiteralPath $pidPath)
$procInfo = Get-CimInstance Win32_Process -Filter "ProcessId=$gatewayPid" -ErrorAction SilentlyContinue
if ($procInfo -and $procInfo.CommandLine -match 'gateway\.server') {
    Stop-Process -Id $gatewayPid
    Write-Output "Đã dừng Desk Buddy trên cổng $Port."
} elseif ($procInfo) { throw 'PID đã được ứng dụng khác sử dụng; không dừng tiến trình đó.' }
Remove-Item -LiteralPath $pidPath
