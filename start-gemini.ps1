# Run from Windows PowerShell. The saved credential belongs to the current Windows user.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    $python = (Get-Command python.exe).Source
}
$oldPath = $env:PYTHONPATH
$oldKey = $env:GEMINI_API_KEY
$oldRetries = $env:EVIDENCEGUARD_RETRIES
try {
    if (Test-Path -LiteralPath '..\evidenceguard-deps\uvicorn') {
        if (-not (Test-Path -LiteralPath '.venv\Scripts\python.exe')) {
            $env:PYTHONPATH = "$(Resolve-Path ..\evidenceguard-deps);$oldPath"
        }
    }
    if ([string]::IsNullOrWhiteSpace($oldKey)) {
        $file = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'EvidenceGuard\gemini-key.dpapi'
        if (-not (Test-Path -LiteralPath $file)) { throw 'No saved Windows key. Configure GEMINI_API_KEY first.' }
        $secret = Get-Content -LiteralPath $file -Raw | ForEach-Object { $_.Trim() } | ConvertTo-SecureString
        $env:GEMINI_API_KEY = [Net.NetworkCredential]::new('', $secret).Password.Trim()
        $secret.Dispose()
        if (-not $env:GEMINI_API_KEY) { throw 'Empty saved key.' }
    }
    if (-not $oldRetries) { $env:EVIDENCEGUARD_RETRIES = '1' }
    & $python -m uvicorn server:app --host 127.0.0.1 --port 8765 --no-access-log
} finally {
    $env:GEMINI_API_KEY = $oldKey
    $env:EVIDENCEGUARD_RETRIES = $oldRetries
    $env:PYTHONPATH = $oldPath
}
