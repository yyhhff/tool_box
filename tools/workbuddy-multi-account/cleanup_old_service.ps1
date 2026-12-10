# cleanup_old_service.ps1 (TASK-0052)
# Kill stale instances of THIS tool before restart. Two sources of PIDs:
#   1. port.json written by the previous instance (authoritative),
#   2. any LISTENING process in the historical port range 8000-8029, so old
#      instances from before the dedicated 8010-8029 range are also cleaned up.
# A process is only stopped when its command line looks like this tool's server
# (server.py / server:app) and does NOT look like french-learner (app:app).
# Zombies without a CIM command line are skipped, never guessed at.
# The WorkBuddy client itself is never touched. Keep this file ASCII-only.
param(
    [string]$PortFile = '',
    [int]$PortStart   = 8000,
    [int]$PortEnd     = 8029,
    [switch]$DryRun   # report what would be stopped, do not actually stop anything
)

$ErrorActionPreference = 'SilentlyContinue'
if (-not $PortFile) {
    $PortFile = Join-Path $PSScriptRoot '..\..\data\cache\workbuddy-multi-account\port.json'
}

$targets = @()
$conns = @()

# Source 1: the registry's pid. Works even if the listener is half-dead.
if (Test-Path -LiteralPath $PortFile) {
    try {
        $reg = (Get-Content -LiteralPath $PortFile -Raw -Encoding UTF8) | ConvertFrom-Json
        if ($null -ne $reg -and [string]$reg.schema -eq '1' -and [string]$reg.service -eq 'workbuddy-multi-account') {
            $regPid = 0
            if ([int]::TryParse([string]$reg.pid, [ref]$regPid) -and $regPid -gt 0) {
                $targets += $regPid
            }
        }
    } catch {}
}

# Source 2: everyone listening in this tool's dedicated range.
try {
    $conns = @(Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue |
               Where-Object { $_.LocalPort -ge $PortStart -and $_.LocalPort -le $PortEnd })
    for ($i = 0; $i -lt $conns.Count; $i++) { $targets += [int]$conns[$i].OwningProcess }
} catch {}

# Fallback for systems without Get-NetTCPConnection.
if ($conns.Count -eq 0) {
    $lines = @(netstat -ano -p tcp)
    for ($i = 0; $i -lt $lines.Count; $i++) {
        $ln = [string]$lines[$i]
        if (-not $ln.Contains('LISTENING')) { continue }
        if ($ln -match ':(\d+)\s' -and [int]$Matches[1] -ge $PortStart -and [int]$Matches[1] -le $PortEnd) {
            $parts = $ln.Trim().Split()
            $targets += [int]$parts[$parts.Length - 1]
        }
    }
}

$seen = @()
$killed = 0
$skipped = 0
for ($i = 0; $i -lt $targets.Count; $i++) {
    $pid2 = [int]$targets[$i]
    if ($pid2 -le 0 -or $seen -contains $pid2) { continue }
    $seen += $pid2
    $proc = Get-CimInstance Win32_Process -Filter ('ProcessId=' + $pid2)
    $cl = if ($proc) { [string]$proc.CommandLine } else { '' }
    $exePath = if ($proc) { [string]$proc.ExecutablePath } else { '' }
    # french-learner now runs BOTH `uvicorn app:app` (main panel) and
    # `asr_service\server.py` (ASR, port 8011). Matching only `server.py`
    # would kill the ASR service, so exclude every known french-learner marker.
    $isOtherTool  = ($cl -match 'app:app') -or ($cl -match 'asr_service') -or
                    ($cl -match 'french-learner') -or ($exePath -match 'french-learner')
    $isToolScript = ($cl -match 'server\.py') -or ($cl -match 'server:app')
    if ($isToolScript -and -not $isOtherTool) {
        if ($DryRun) {
            Write-Host ("[cleanup][dryrun] would stop stale service PID={0} CMD={1}" -f $pid2, $cl)
            $killed++
        } else {
            Write-Host ("[cleanup] stale service PID={0}, stopping..." -f $pid2)
            try {
                Stop-Process -Id $pid2 -Force -ErrorAction Stop
                $killed++
            } catch {
                Write-Host ("[cleanup] WARN: could not stop PID={0}: {1}" -f $pid2, $_.Exception.Message)
            }
        }
    } else {
        $skipped++
    }
}

if ($killed -gt 0 -and -not $DryRun) {
    Start-Sleep -Milliseconds 800
    Write-Host ("[cleanup] stopped {0} stale service(s)" -f $killed)
} elseif ($seen.Count -eq 0) {
    Write-Host ("[cleanup] no stale instance found in {0}-{1}, nothing to do" -f $PortStart, $PortEnd)
} elseif ($killed -eq 0) {
    Write-Host ("[cleanup] {0} process(es) in range not identified as this tool; skipped" -f $skipped)
}

# Registry of a killed instance is stale by definition; remove it so the
# browser helper cannot pick up an address that no longer serves this tool.
if (-not $DryRun -and $killed -gt 0 -and (Test-Path -LiteralPath $PortFile)) {
    Remove-Item -LiteralPath $PortFile -Force -ErrorAction SilentlyContinue
}
