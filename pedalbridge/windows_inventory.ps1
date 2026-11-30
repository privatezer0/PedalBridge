$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
function Get-PhysicalStadium($Instance) {
    if ($Instance -notmatch '^USB\\') { return $null }
    for ($n=0; $n -lt 12 -and $Instance; $n++) {
        $device = Get-PnpDevice -InstanceId $Instance -ErrorAction SilentlyContinue
        if ($Instance -match '^USB\\VID_0E41&PID_[0-9A-F]{4}\\([^\\]+)$' -and $device.FriendlyName -match 'Helix Stadium') {
            # Read the serial from the device instance, not the FriendlyName match.
            $serial = ($Instance -split '\\')[-1]
            if ($serial -and $serial -notmatch '&') { return $serial }
        }
        $Instance = (Get-PnpDeviceProperty -InstanceId $Instance -KeyName 'DEVPKEY_Device_Parent' -ErrorAction SilentlyContinue).Data
    }
    return $null
}
$adapters = @(Get-NetAdapter -IncludeHidden | ForEach-Object {
    $serial = Get-PhysicalStadium $_.PnPDeviceID
    @{ index=[int]$_.ifIndex; stadium=[bool]$serial; serial=$serial }
})
$neighbors = @(Get-NetNeighbor -ErrorAction SilentlyContinue | Where-Object { $_.State -notin @('Unreachable','Incomplete') } | ForEach-Object { @{index=[int]$_.InterfaceIndex;address=$_.IPAddress} })
$addresses = @(Get-NetIPAddress -ErrorAction SilentlyContinue | Where-Object { $_.AddressState -eq 'Preferred' } | ForEach-Object {$_.IPAddress})
@{adapters=$adapters;neighbors=$neighbors;addresses=$addresses} | ConvertTo-Json -Depth 5 -Compress
