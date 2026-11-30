"""Read-only Windows network inventory. No driver, route or adapter changes."""
import hashlib,ipaddress,json,pathlib,subprocess,time

_cache=(0,None)
def inventory():
    global _cache
    if time.monotonic()-_cache[0]<.5 and _cache[1] is not None:return _cache[1]
    script=pathlib.Path(__file__).with_name('windows_inventory.ps1')
    result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script.read_text()],capture_output=True,text=True,encoding='utf-8',timeout=5,check=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    value=json.loads(result.stdout)
    if not isinstance(value,dict):raise RuntimeError('Windows network inventory unavailable')
    _cache=(time.monotonic(),value);return value

def stadium_adapters(value):
    return [a for a in value.get('adapters',[]) if a.get('stadium') is True and isinstance(a.get('serial'),str) and a['serial'] and '&' not in a['serial'] and isinstance(a.get('index'),int)]

def usb_interfaces():return {str(a['index']) for a in stadium_adapters(inventory())}

def usb_identity(interface):
    matches={hashlib.sha256(a['serial'].encode()).hexdigest() for a in stadium_adapters(inventory()) if str(a['index'])==str(interface)}
    return next(iter(matches)) if len(matches)==1 else None

def route_interface(host):
    try:
        address=ipaddress.ip_address(host.split('%')[0]);scope=host.partition('%')[2]
        if scope and not scope.isdigit():return None
        # Input is parsed as an IP address before reaching this fixed command.
        result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',"(Find-NetRoute -RemoteIPAddress '"+str(address)+(('%'+scope) if scope else '')+"' -ErrorAction Stop | Select-Object -Last 1).InterfaceIndex"],capture_output=True,text=True,timeout=3,check=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        return str(int(result.stdout.strip()))
    except (ValueError,OSError,subprocess.SubprocessError):return None

def usb_peers():
    value=inventory();interfaces={str(a['index']) for a in stadium_adapters(value)};result=[]
    for row in value.get('neighbors',[]):
        if str(row.get('index')) not in interfaces:continue
        try:
            ip=ipaddress.ip_address(row['address'].split('%')[0])
            if ip.is_multicast or ip.is_unspecified or ip.is_loopback:continue
            host=str(ip)+('%'+str(row['index']) if ip.version==6 and ip.is_link_local else '')
            if host not in result:result.append(host)
        except (ValueError,KeyError,TypeError):continue
    return result[:8]

def addresses():return inventory().get('addresses',[])
