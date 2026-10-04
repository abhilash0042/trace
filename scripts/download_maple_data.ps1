# Download Maple Bank Collections Hackathon dataset from Hugging Face.
# Requires ~10 GB free (16 GB with voice). See docs/reference/CIBC-Hackathon-Build-Phase-Instructions.pdf

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$DataDir = Join-Path $Root "maple_data"

python -m pip install -U huggingface_hub

python -c @"
from huggingface_hub import snapshot_download
snapshot_download(
    repo_id='nuxsh/maple-collections-hackathon',
    repo_type='dataset',
    local_dir=r'$DataDir',
)
"@

Push-Location $DataDir
if (-not (Test-Path "maple_collections_release\README.md")) {
    Expand-Archive -Path "maple_collections_release.zip" -DestinationPath $DataDir -Force
}
if (-not (Test-Path "maple_collections_voice\files\voice")) {
    tar -xf maple_collections_voice.zip
}
$releaseFiles = Join-Path $DataDir "maple_collections_release\files"
$voiceFiles = Join-Path $DataDir "maple_collections_voice\files"
if (Test-Path $voiceFiles) {
    New-Item -ItemType Directory -Force -Path $releaseFiles | Out-Null
    robocopy $voiceFiles $releaseFiles /E /NFL /NDL /NJH /NJS | Out-Null
}
Pop-Location

Write-Host "Done. Read maple_data\maple_collections_release\README.md first."
