param([string]$Configuration = 'Release', [switch]$NoRestore)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$proj = Join-Path $root 'src\SilverPalaceExtractor\SilverPalaceExtractor.csproj'
$csc = Join-Path $root 'research\dotnet-roslyn'
$buildArgs = @('build', $proj, '-c', $Configuration, '-v', 'm', '-p:UseSharedCompilation=false', '-p:CUE4PARSE_SKIP_NATIVE=true', "-p:CscToolPath=$csc")
if ($NoRestore) { $buildArgs += '--no-restore' }
& dotnet @buildArgs
exit $LASTEXITCODE
