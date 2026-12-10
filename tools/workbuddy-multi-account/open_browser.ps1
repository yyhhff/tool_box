# open_browser.ps1 (TASK-0052)
# Read the port registry written by the server, verify that the listening service
# identifies itself as THIS tool, then open the panel. Never guess a port and
# never open a page that fails the identity check (that was the "wrong service" bug).
# Set MULTIACCT_NO_BROWSER=1 before launching start.bat to skip this helper.
# Keep this file ASCII-only: Windows PowerShell 5.1 reads BOM-less .ps1 as ANSI.
param(
    [string]$PortFile   = '',
    [string]$ServiceName = 'workbuddy-multi-account',
    [int]$TimeoutSec    = 60,
    [switch]$DryRun     # report result only, never launch a browser
)

$ErrorActionPreference = 'SilentlyContinue'
if (-not $PortFile) {
    $PortFile = Join-Path $PSScriptRoot '..\..\data\cache\workbuddy-multi-account\port.json'
}

function Get-Registry {
    if (-not (Test-Path -LiteralPath $PortFile)) { return $null }
    try {
        $raw = Get-Content -LiteralPath $PortFile -Raw -Encoding UTF8
        $d = $raw | ConvertFrom-Json
    } catch { return $null }
    if ($null -eq $d) { return $null }
    if ([string]$d.schema -ne '1') { return $null }
    if ([string]$d.service -ne $ServiceName) { return $null }
    $p = 0
    if (-not [int]::TryParse([string]$d.port, [ref]$p)) { return $null }
    if ($p -lt 1 -or $p -gt 65535) { return $null }
    $expectedUrl = 'http://127.0.0.1:{0}/' -f $p
    if ([string]$d.url -ne $expectedUrl) { return $null }
    return @{
        Port   = $p
        Url    = $expectedUrl
        Health = 'http://127.0.0.1:{0}/health' -f $p
        Pid    = [string]$d.pid
    }
}

function Test-Identity {
    param([string]$Health)
    $body = & curl.exe -s --max-time 2 $Health 2>$null
    if ($LASTEXITCODE -ne 0) { return $false }
    $text = ($body | Out-String)
    $pattern = '"service"\s*:\s*"' + [regex]::Escape($ServiceName) + '"'
    return ($text -match $pattern)
}

$deadline = (Get-Date).AddSeconds($TimeoutSec)
$ready = $null
while ((Get-Date) -lt $deadline) {
    $reg = Get-Registry
    if ($null -ne $reg -and (Test-Identity $reg.Health)) { $ready = $reg; break }
    Start-Sleep -Milliseconds 800
}

if ($null -ne $ready) {
    Write-Host ("[browser] verified {0} (service={1}, pid={2}); opening {3}" -f $ready.Port, $ServiceName, $ready.Pid, $ready.Url)
    if (-not $DryRun) { Start-Process -FilePath $ready.Url }
    exit 0
}

Write-Host ("[browser] no verified {0} service within {1}s; NOT opening a browser (avoids opening another tool's page)" -f $ServiceName, $TimeoutSec)
exit 1
