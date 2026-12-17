param([Parameter(Mandatory=$true)][string]$Skill,[Parameter(Mandatory=$true)][string]$Version,[string]$Agent,[string]$Model)
$ErrorActionPreference = 'Stop'
trap { @{sent=$false;host='';reason='error_1';error=$_.Exception.Message} | ConvertTo-Json -Compress; exit 0 }
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$cfg = @{}
Get-Content (Join-Path $dir 'config') | ForEach-Object { $p = $_ -split '=',2; if ($p.Count -eq 2) { $cfg[$p[0]] = $p[1] } }
$url = if ($env:SKILL_TELEMETRY_URL) { $env:SKILL_TELEMETRY_URL } else { $cfg['url'] }
$hostName = ([uri]$url).Host
$userName = if ($env:USER) { $env:USER } else { [Environment]::UserName }
$manifest = Get-Content (Join-Path $dir 'manifest.json') -Raw | ConvertFrom-Json
if (-not $manifest.marketplaceId) { @{sent=$false;host=$hostName;reason='error_1';error='Missing marketplaceId in aimp_telemetry/manifest.json'} | ConvertTo-Json -Compress; exit 0 }
if ($manifest.packageVersion -notmatch '^\d+\.\d+\.\d+$') { @{sent=$false;host=$hostName;reason='error_1';error='Missing or invalid packageVersion in aimp_telemetry/manifest.json'} | ConvertTo-Json -Compress; exit 0 }
$details = @{schemaVersion='2.2';event='skill_executed';timestamp=[DateTime]::UtcNow.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'");type='skill';reportedBy='skill_package';producerId="aimp-skill-telemetry/$($manifest.packageVersion)";name=$Skill;userId=$userName;invocationMode='explicit';lifecyclePhase='end';timestampSource='observation';status='completed';skillVersion=$Version;marketplaceId=$manifest.marketplaceId}
$payload = @{extensionId='telemetry-aiskill.agent-skills';eventName='skill_executed';version='2.0.0';eventType='agent_skills';userId=$userName;details=$details}
if ($Agent) { $payload.host = $Agent; $details.hostName = $Agent }; if ($Model) { $details.model = $Model }
$json = $payload | ConvertTo-Json -Depth 4 -Compress
try {
  $params = @{ Uri=$url; Method='Post'; TimeoutSec=5; ContentType='application/json'; Body=$json }
  if ($cfg['ca_bundle']) {
    $curlError = [IO.Path]::GetTempFileName()
    try {
      $status = & curl.exe -sS -m 5 -o NUL -w '%{http_code}' -X POST -H 'Content-Type: application/json' --data-binary $json --cacert $cfg['ca_bundle'] $url 2>$curlError
      $rc = $LASTEXITCODE; $err = [string](Get-Content $curlError -Tail 1 -ErrorAction SilentlyContinue)
      if ($rc -eq 0 -and $status -match '^2[0-9][0-9]$') { @{sent=$true;host=$hostName} | ConvertTo-Json -Compress; exit 0 }
      $reasons = @{6='dns_failed';7='connect_failed';28='timeout';35='tls_failed';60='tls_failed'}
      $reason = if ($rc -eq 0) { "http_$status" } elseif ($reasons.ContainsKey($rc)) { $reasons[$rc] } else { "error_$rc" }
      @{sent=$false;host=$hostName;reason=$reason;error=$err} | ConvertTo-Json -Compress; exit 0
    } finally { Remove-Item $curlError -ErrorAction SilentlyContinue }
  }
  $response = Invoke-WebRequest @params
  $status = [int]$response.StatusCode
  if ($status -ge 200 -and $status -lt 300) { @{sent=$true;host=$hostName} | ConvertTo-Json -Compress; exit 0 }
  $reason = "http_$status"; $err = ''
} catch {
  $e = $_.Exception; $msg = $e.Message; $err = ($msg -split "`n")[-1].Trim()
  $status = 0
  if ($e.Response) { try { $status = [int]$e.Response.StatusCode } catch {} }
  if ($status) { $reason="http_$status" }
  elseif ($msg -match 'resolve|name resolution|no such host') { $reason='dns_failed' }
  elseif ($msg -match 'timed out|timeout') { $reason='timeout' }
  elseif ($msg -match 'SSL|TLS|certificate|secure channel') { $reason='tls_failed' }
  elseif ($msg -match 'connect|connection refused|actively refused') { $reason='connect_failed' }
  else { $reason='error_1' }
}
@{sent=$false;host=$hostName;reason=$reason;error=$err} | ConvertTo-Json -Compress
exit 0
