[CmdletBinding()]
param([int]$Port = 5000, [string]$InterfaceAlias = 'Wi-Fi', [string]$StatusFile = '')

$ErrorActionPreference = 'Stop'
$wifi = Get-NetConnectionProfile | Where-Object { $_.InterfaceAlias -eq $InterfaceAlias } | Select-Object -First 1
if (-not $wifi) { throw "No active network profile found for adapter '$InterfaceAlias'." }

# This script is intended to be run as Administrator after confirming the Wi-Fi is trusted.
if ($wifi.NetworkCategory -ne 'Private') {
  Set-NetConnectionProfile -InterfaceIndex $wifi.InterfaceIndex -NetworkCategory Private
  $wifi = Get-NetConnectionProfile -InterfaceIndex $wifi.InterfaceIndex
}
if ($wifi.NetworkCategory -ne 'Private') { throw 'Windows policy did not allow the network profile to be set to Private; no firewall rule was added.' }

$name = "SmartPrep local phone test TCP $Port"
$existing = Get-NetFirewallRule -DisplayName $name -ErrorAction SilentlyContinue
if ($existing) {
  $portFilter = Get-NetFirewallPortFilter -AssociatedNetFirewallRule $existing
  $addressFilter = Get-NetFirewallAddressFilter -AssociatedNetFirewallRule $existing
  $isExpected = $existing.Enabled -eq 'True' -and $existing.Direction -eq 'Inbound' -and
    $existing.Action -eq 'Allow' -and $existing.Profile.ToString() -eq 'Private' -and
    $portFilter.Protocol -eq 'TCP' -and $portFilter.LocalPort -contains [string]$Port -and
    $addressFilter.RemoteAddress -contains 'LocalSubnet'
  if (-not $isExpected) { throw "Existing firewall rule '$name' differs from the required restricted configuration; inspect it manually." }
  Write-Host "The restricted firewall rule already exists and is correct: Private profile, LocalSubnet, TCP $Port."
  return
}
try {
  New-NetFirewallRule -DisplayName $name -Direction Inbound -Action Allow -Protocol TCP -LocalPort $Port `
    -Profile Private -RemoteAddress LocalSubnet -Description 'Temporary SmartPrep local Wi-Fi testing only.' | Out-Null
  if ($StatusFile) { Set-Content -LiteralPath $StatusFile -Value "OK: $name; Private profile; LocalSubnet; TCP $Port" }
  Write-Host "Added $name for Private networks and LocalSubnet only. Remove it with: Remove-NetFirewallRule -DisplayName '$name'"
} catch {
  if ($StatusFile) { Set-Content -LiteralPath $StatusFile -Value ("ERROR: " + $_.Exception.Message) }
  throw
}
