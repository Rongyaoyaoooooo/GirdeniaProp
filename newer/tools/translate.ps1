$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot/../repo"
$logs=(Resolve-Path ../work).Path
$env:DOTNET_CLI_HOME=$logs
$env:DOTNET_CLI_TELEMETRY_OPTOUT=1
$env:PATH="C:/Program Files/dotnet;$env:PATH"
$Threads=8
$ws=$pwd
$Newer=$true
$translator = Join-Path $ws 'translator\src\Translator.Cli\bin\Release\net8.0\Translator.Cli.dll'
$project = if ($Newer) { 'projects/nsmbw/recomp-newer.yml' } else { 'projects/nsmbw/recomp.yml' }

function Invoke-Step([string]$Name, [string[]]$Arguments) {
    $log = Join-Path $logs "rebuild-$Name.log"
    $ErrorActionPreference = 'Continue'
    & dotnet $translator @Arguments 2>&1 | ForEach-Object { "$_" } | Out-File -LiteralPath $log -Encoding utf8
    $code = $LASTEXITCODE
    $ErrorActionPreference = 'Stop'
    if ($code -ne 0) { Get-Content $log -Tail 20; throw "translator step '$Name' failed ($code); see $log" }
    "$Name ok"
}

    Invoke-Step 'translate' @('translate-recursive', '0x80004050', '--project', $project,
        '--outdir', 'generated/functions', '--output-metadata', 'generated/base_translation_output.json',
        '--production-source-bundle', 'generated/base_translation_sources.bin',
        '--no-function-files', '--prune-stale', '--threads', "$Threads")
    Invoke-Step 'manifest' @('emit-base-manifest', '--project', $project, '--out', 'build/base',
        '--functions-dir', 'generated/functions', '--translation-output-metadata',
        'generated/base_translation_output.json', '--region', 'E')
    Invoke-Step 'data-init' @('generate-data-init', '--project', $project)
    Invoke-Step 'shards' @('emit-build-shards', '--project', $project, '--base-metadata',
        'generated/base_translation_output.json', '--base-functions-dir', 'generated/functions',
        '--native-source-dir', 'runtime/src', '--out', 'generated/build_shards')
