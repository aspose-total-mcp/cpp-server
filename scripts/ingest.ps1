$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$product = 'words'
$forward = @($args)
if ($forward.Count -gt 0 -and $forward[0] -in @('words','tex','cells')) {
    $product = $forward[0].ToLowerInvariant()
    $forward = @($forward | Select-Object -Skip 1)
} elseif ($forward.Count -gt 0 -and -not $forward[0].StartsWith('--')) {
    throw 'Usage: ingest.ps1 [words|tex|cells] [ingestion options]'
}
$workspace = "$root/engine"
if ($product -eq 'cells') { $workspace = "$root/workspaces/cells-cpp" }
foreach ($argument in $forward) {
    if ($argument -match '^--(workspace|catalog|python)') {
        throw 'Use the fixed deployment workspace, catalog and interpreter.'
    }
}
& "$PSScriptRoot/run-engine.ps1" -m adcs.plugins.cli "aspose.$product.cpp" --catalog "$root/config/product-platform-plugins.json" --workspace "$workspace" --python "$root/plugins/$product-cpp/.venv/Scripts/python.exe" @forward
exit $LASTEXITCODE
