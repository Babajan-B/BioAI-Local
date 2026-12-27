param([switch]$NoModels, [switch]$AllCompatible)
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
python -c "import sys; assert (3,11)<=sys.version_info[:2]<(3,14), 'Use Python 3.11-3.13'"
if ($LASTEXITCODE -ne 0) { throw 'Python version check failed' }
python -m venv .venv
if ($LASTEXITCODE -ne 0) { throw 'Virtual environment creation failed' }
& .\.venv\Scripts\python.exe -m pip install -e '.[test]'
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
if ($NoModels) { Write-Host 'Skipping model downloads.' }
elseif (Get-Command ollama -ErrorAction SilentlyContinue) {
    $setupArgs = @('setup-models')
    if ($AllCompatible) { $setupArgs += '--all-compatible' }
    & .\.venv\Scripts\bioai.exe @setupArgs
    if ($LASTEXITCODE -ne 0) { Write-Warning 'Model setup incomplete. Resolve the issue and rerun bioai setup-models.' }
} else { Write-Host 'Install Ollama from https://ollama.com/download, then run .\.venv\Scripts\bioai.exe setup-models' }
Write-Host 'Launch: .\.venv\Scripts\bioai.exe workstation'
Write-Host 'Non-LLM-only launch: .\.venv\Scripts\bioai.exe serve'
