param([string]$Configuration = 'Release')
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$bin = Join-Path $root "src\SilverPalaceExtractor\bin\$Configuration\net10.0"
$dist = Join-Path $root 'dist'

if (-not (Test-Path (Join-Path $bin 'spe-cli.dll'))) {
    throw "未找到构建输出 $bin\spe-cli.dll，请先运行 scripts/build.ps1"
}
if (Test-Path $dist) { Remove-Item -LiteralPath $dist -Recurse -Force }
New-Item -ItemType Directory -Path $dist -Force | Out-Null
Copy-Item -Path (Join-Path $bin '*') -Destination $dist -Recurse -Force
# The GUI resolves spe-cli.dll beside itself and the bundled keys.json in the same folder.
Copy-Item -LiteralPath (Join-Path $root 'src\gui\sp_extract_gui.py') -Destination (Join-Path $dist 'sp_extract_gui.py') -Force

$runGui = @'
@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
where py >nul 2>nul
if not errorlevel 1 (
  py -3.13 "%~dp0sp_extract_gui.py"
  goto :eof
)
python "%~dp0sp_extract_gui.py"
'@
Set-Content -LiteralPath (Join-Path $dist 'run_gui.cmd') -Value $runGui -Encoding ascii

$runCli = @'
@echo off
chcp 65001 >nul
dotnet "%~dp0spe-cli.dll" %*
'@
Set-Content -LiteralPath (Join-Path $dist 'run_cli.cmd') -Value $runCli -Encoding ascii

# Documentation alongside the runnable build.
Copy-Item -LiteralPath (Join-Path $root 'README.md') -Destination (Join-Path $dist 'README.md') -Force
Copy-Item -LiteralPath (Join-Path $root 'THIRD-PARTY-NOTICES.md') -Destination (Join-Path $dist 'THIRD-PARTY-NOTICES.md') -Force
Copy-Item -LiteralPath (Join-Path $root 'LICENSE') -Destination (Join-Path $dist 'LICENSE') -Force
if (Test-Path (Join-Path $root 'docs')) {
    Copy-Item -LiteralPath (Join-Path $root 'docs') -Destination (Join-Path $dist 'docs') -Recurse -Force
}
Write-Output "打包完成: $dist ($((Get-ChildItem -LiteralPath $dist).Count) entries)"
