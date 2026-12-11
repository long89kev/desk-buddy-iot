param([switch]$Demo, [switch]$Lab)
$ErrorActionPreference = 'Stop'
$pioCommand = Get-Command pio -ErrorAction SilentlyContinue
$pioExe = if ($pioCommand) { $pioCommand.Source } else { Join-Path $env:USERPROFILE '.platformio\penv\Scripts\pio.exe' }
if (-not (Test-Path -LiteralPath $pioExe)) { throw 'Không tìm thấy PlatformIO Core (pio).' }
$environments = @('yolo_uno','s3_relay')
if ($Demo) { $environments += 'yolo_uno_demo' }
if ($Lab) { $environments += @('yolo_lab_sensors','s3_lab_relays') }
$environmentArgs = @()
foreach ($name in $environments) { $environmentArgs += @('-e',$name) }
& $pioExe run -d $PSScriptRoot @environmentArgs
if ($LASTEXITCODE -ne 0) { throw 'Build firmware thất bại; chưa cập nhật gói releases.' }
$releaseDir = Join-Path $PSScriptRoot 'releases'
New-Item -ItemType Directory -Path $releaseDir -Force | Out-Null
$artifacts = foreach ($name in $environments) {
    $source = Join-Path $PSScriptRoot ".pio\build\$name\firmware.bin"
    $target = Join-Path $releaseDir "$name.bin"
    Copy-Item -LiteralPath $source -Destination $target -Force
    @{ environment=$name; file="$name.bin"; bytes=(Get-Item -LiteralPath $target).Length; sha256=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant() }
}
$sourceFiles = @('platformio.ini','src/main.cpp','src/environment_sensors.cpp',
                 'include/relay_logic.h','include/config.example.h','include/environment_sensors.h')
if ($Lab) { $sourceFiles += @('src/lab_sensors.cpp','src/lab_relays.cpp','include/lab_serial.h') }
$sources = foreach ($relative in $sourceFiles) {
    @{ file=$relative; sha256=(Get-FileHash -LiteralPath (Join-Path $PSScriptRoot $relative) -Algorithm SHA256).Hash.ToLowerInvariant() }
}
@{
    built_utc=[DateTime]::UtcNow.ToString('o')
    platform='espressif32@6.12.0'; arduino_json='6.21.5'
    config_local_present=(Test-Path -LiteralPath (Join-Path $PSScriptRoot 'include\config.local.h'))
    hardware_tested=$false
    note='Application images only. Default zero MACs disable ESP-NOW. Configure peers, rebuild, then use PlatformIO upload for complete flashing.'
    artifacts=@($artifacts); sources=@($sources)
} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $releaseDir 'manifest.json') -Encoding utf8
Write-Output "Build và SHA-256: $releaseDir"
