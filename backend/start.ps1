[CmdletBinding()]
param([switch]$Lan)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

$workspace = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$pythonCandidates = @(
  (Join-Path $PSScriptRoot '.venv\Scripts\python.exe'),
  (Join-Path $workspace '.venv\Scripts\python.exe')
)
$python = $pythonCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $python) { throw 'Python environment not found. Create a venv and install backend\requirements.txt first.' }

$listenAddress = '127.0.0.1'
if ($Lan) {
  $wifi = Get-NetConnectionProfile | Where-Object { $_.InterfaceAlias -match 'Wi-Fi' } | Select-Object -First 1
  if (-not $wifi -or $wifi.NetworkCategory -ne 'Private') {
    throw 'LAN mode refused: connect to trusted Wi-Fi and set its Windows network profile to Private first.'
  }
  $ruleName = 'SmartPrep local phone test TCP 5000'
  $rule = Get-NetFirewallRule -DisplayName $ruleName -ErrorAction SilentlyContinue
  if (-not $rule -or $rule.Profile.ToString() -notmatch 'Private') {
    throw 'LAN mode refused: run enable-private-lan-firewall.ps1 as Administrator to add the Private-only local-subnet rule.'
  }
  $remote = Get-NetFirewallAddressFilter -AssociatedNetFirewallRule $rule
  if ($remote.RemoteAddress -notcontains 'LocalSubnet') {
    throw 'LAN mode refused: the firewall rule is not restricted to the local subnet.'
  }
  $configuration = Get-NetIPConfiguration -InterfaceIndex $wifi.InterfaceIndex
  $listenAddress = $configuration.IPv4Address | ForEach-Object IPAddress | Where-Object { $_ -notlike '169.254.*' } | Select-Object -First 1
  if (-not $listenAddress) { throw 'Could not find a usable IPv4 address for the active Wi-Fi adapter.' }
  $configuredHosts = @()
  if ($env:TRUSTED_HOSTS) {
    $configuredHosts += $env:TRUSTED_HOSTS -split ',' | ForEach-Object { $_.Trim() } | Where-Object { $_ }
  } elseif (Test-Path -LiteralPath '.env') {
    $hostLine = Get-Content -LiteralPath '.env' | Where-Object { $_ -match '^\s*TRUSTED_HOSTS\s*=' } | Select-Object -First 1
    if ($hostLine) { $configuredHosts += (($hostLine -split '=', 2)[1].Trim(' ', '"', "'")) -split ',' | ForEach-Object { $_.Trim() } | Where-Object { $_ } }
  }
  $env:TRUSTED_HOSTS = (@($configuredHosts + $listenAddress + 'localhost' + '127.0.0.1' | Select-Object -Unique) -join ',')
}

Write-Host "SmartPrep listening on http://${listenAddress}:5000 (debugger and reloader disabled). Press Ctrl+C to stop."
& $python -m flask --app run run --host $listenAddress --port 5000 --no-debugger --no-reload
exit $LASTEXITCODE
