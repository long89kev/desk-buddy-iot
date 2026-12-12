param(
    [int]$Port = 8765,
    [ValidateSet('simulation','hardware')][string]$Mode = 'simulation',
    [ValidatePattern('^COM[1-9][0-9]*$')][string]$SerialPort,
    [ValidatePattern('^https://[a-zA-Z0-9.-]+(:[0-9]+)?$')][string]$HttpsOrigin
)
$ErrorActionPreference = 'Stop'
if ($Mode -eq 'hardware' -and -not $SerialPort) { throw 'Hardware cần -SerialPort COMx của Yolo UNO.' }
if ($Mode -eq 'simulation' -and $SerialPort) { throw '-SerialPort chỉ dùng với -Mode hardware.' }
Set-Location -LiteralPath $PSScriptRoot
$runtimePython = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$pythonCandidates = @(
    (Join-Path $PSScriptRoot '.venv\Scripts\python.exe'),
    $runtimePython
)
$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if ($pythonCmd -and $pythonCmd.Source -notlike '*WindowsApps*') { $pythonCandidates += $pythonCmd.Source }
$pyCmd = Get-Command py -ErrorAction SilentlyContinue
if ($pyCmd) { $pythonCandidates += $pyCmd.Source }
$pythonExe = $pythonCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $pythonExe) { throw 'Không tìm thấy Python 3.10+. Cài Python rồi chạy python -m gateway.server.' }
$url = "http://127.0.0.1:$Port"
$health = $null
try {
    $health = Invoke-RestMethod -Uri "$url/api/health" -TimeoutSec 2
} catch {}
if ($health) {
    if ($health.app -eq 'desk-buddy') {
        if ($health.mode -ne $Mode) { throw "Cổng $Port đang chạy chế độ $($health.mode). Chọn -Port khác cho $Mode." }
        if ($HttpsOrigin) {
            try {
                Invoke-RestMethod -Uri "$url/api/health" -Headers @{ Host = $HttpsOrigin.Substring(8) } -TimeoutSec 2 | Out-Null
            } catch {
                throw "Desk Buddy trên cổng $Port chưa chấp nhận $HttpsOrigin. Chạy .\stop.ps1 -Port $Port rồi khởi động lại với -HttpsOrigin."
            }
        }
        Write-Output "Desk Buddy đang chạy: $url ($Mode)"; exit 0
    }
    throw "Cổng $Port đang được ứng dụng khác sử dụng."
}
$dataDir = Join-Path $PSScriptRoot 'data'
New-Item -ItemType Directory -Path $dataDir -Force | Out-Null
$gatewayArgs = @('-m','gateway.server','--port',"$Port",'--mode',$Mode)
if ($SerialPort) { $gatewayArgs += @('--serial-port',$SerialPort) }
if ($HttpsOrigin) { $gatewayArgs += @('--https-origin',$HttpsOrigin) }
$proc = Start-Process -FilePath $pythonExe -ArgumentList $gatewayArgs -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $dataDir "server-$Port.stdout.log") -RedirectStandardError (Join-Path $dataDir "server-$Port.stderr.log") -PassThru
$proc.Id | Set-Content -LiteralPath (Join-Path $dataDir "server-$Port.pid")
for ($attempt = 0; $attempt -lt 25; $attempt++) {
    Start-Sleep -Milliseconds 200
    try {
        $health = Invoke-RestMethod -Uri "$url/api/health" -TimeoutSec 1
        if ($health.app -eq 'desk-buddy') { Write-Output "Desk Buddy sẵn sàng: $url"; exit 0 }
    } catch {}
    if ($proc.HasExited) { throw "Gateway không khởi động được. Xem data\server-$Port.stderr.log" }
}
throw "Chưa nhận được phản hồi gateway. Xem data\server-$Port.stderr.log."
