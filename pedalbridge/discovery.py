"""Bonjour discovery and read-only identification of a Stadium USB network route."""
import asyncio, ipaddress, json, platform, plistlib, socket, subprocess
from zeroconf import Zeroconf, ServiceBrowser, IPVersion


def usb_interfaces():
    if platform.system()=='Windows':
        from .windows_devices import usb_interfaces as windows_interfaces
        return windows_interfaces()
    if platform.system()=='Darwin':
        tree=plistlib.loads(subprocess.check_output(['ioreg','-a','-r','-c','IOUSBHostDevice','-l'],timeout=3));found=set()
        def visit(node,stadium=False):
            stadium=stadium or 'helix stadium' in str(node.get('USB Product Name','')).lower()
            if stadium and isinstance(node.get('BSD Name'),str):found.add(node['BSD Name'])
            for child in node.get('IORegistryEntryChildren',[]):visit(child,stadium)
        for node in tree:visit(node)
        return found
    from pathlib import Path
    found=set()
    for interface in Path('/sys/class/net').iterdir():
        node=(interface/'device').resolve()
        for parent in [node,*node.parents]:
            product=parent/'product'
            if product.is_file() and 'helix stadium' in product.read_text().lower():found.add(interface.name)
    return found


def route_interface(host):
    if platform.system()=='Windows':
        from .windows_devices import route_interface as windows_route
        return windows_route(host)
    try:
        ipaddress.ip_address(host.split('%')[0])
        if platform.system()=='Darwin':
            output=subprocess.check_output(['route','-n','get']+(['-inet6'] if ':' in host else [])+[host],text=True,timeout=2,stderr=subprocess.DEVNULL)
            return next(line.split(':',1)[1].strip() for line in output.splitlines() if line.strip().startswith('interface:'))
        address,_,scope=host.partition('%')
        args=['ip','-j']+(['-6'] if ':' in address else [])+['route','get',address]
        if scope:
            # Linux iproute2 needs an output interface, not macOS's %zone spelling.
            name=socket.if_indextoname(int(scope)) if scope.isdigit() else scope
            socket.if_nametoindex(name)
            args+=['oif',name]
        rows=json.loads(subprocess.check_output(args,text=True,timeout=2,stderr=subprocess.DEVNULL));return rows[0]['dev']
    except (ValueError,OSError,subprocess.SubprocessError,StopIteration,KeyError,IndexError):return None


def resolve_target(host,mode):
    if mode not in ('automatic','usb','wifi'):raise ValueError('Choose Automatic, USB or Wi-Fi')
    addresses=[]
    for row in socket.getaddrinfo(host,None,socket.AF_UNSPEC,socket.SOCK_STREAM):
        address=row[4][0]
        if row[0]==socket.AF_INET6 and len(row[4])>3 and row[4][3] and '%' not in address:address+='%'+socket.if_indextoname(row[4][3])
        if address not in addresses:addresses.append(address)
    usb=usb_interfaces();choices=[]
    for address in addresses:
        route=route_interface(address);wired=route in usb
        if mode=='usb' and not wired:continue
        if mode=='wifi' and wired:continue
        choices.append((not wired,address,'USB' if wired else 'Wi-Fi/LAN'))
    if not choices:raise RuntimeError('No matching Stadium network route. Connect USB or choose its Wi-Fi address.')
    choices.sort(key=lambda x:x[0]);return choices[0][1:]


def discover(timeout=3):
    class Listener:
        def __init__(self):self.names=set()
        def add_service(self,z,t,n):self.names.add(n)
        def update_service(self,z,t,n):self.names.add(n)
        def remove_service(self,z,t,n):self.names.discard(n)
    import time
    z=Zeroconf(ip_version=IPVersion.All);listener=Listener();browser=ServiceBrowser(z,'_stadiumserver._tcp.local.',listener)
    try:
        time.sleep(timeout);rows=[];usb=usb_interfaces()
        for name in sorted(listener.names):
            info=z.get_service_info('_stadiumserver._tcp.local.',name,timeout=1000)
            if info:
                for address in info.parsed_scoped_addresses():
                    rows.append({'name':name.removesuffix('._stadiumserver._tcp.local.'),'host':address,'port':info.port,'route':'USB' if route_interface(address) in usb else 'Wi-Fi/LAN'})
        peers=asyncio.run(verified_usb_peers())
        existing={r['host'] for r in rows}
        for host,_ in peers:
            if host not in existing:rows.append({'name':'Helix Stadium · USB','host':host,'port':2001,'route':'USB'})
        return rows
    finally:browser.cancel();z.close()


def usb_peers():
    """Only existing neighbor/DHCP entries on a physically identified Stadium USB interface.
    No subnet scan, configuration change or probing of unrelated LAN devices.
    """
    if platform.system()=='Windows':
        from .windows_devices import usb_peers as windows_peers
        return windows_peers()
    found=[]
    for interface in usb_interfaces():
        if platform.system()=='Darwin':
            for command in (['ipconfig','getoption',interface,'server_identifier'],['arp','-an','-i',interface],['ndp','-an']):
                import re
                try:p=subprocess.run(command,capture_output=True,text=True,timeout=2)
                except (OSError,subprocess.SubprocessError):continue
                if command[0]=='ipconfig' and p.returncode==0:found.extend(p.stdout.split())
                if command[0]=='arp':found.extend(re.findall(r'\(([\d.]+)\)',p.stdout))
                if command[0]=='ndp':
                    for line in p.stdout.splitlines():
                        words=line.split()
                        if words and interface in words and '%' in words[0]:found.append(words[0])
        else:
            try:
                for row in json.loads(subprocess.check_output(['ip','-j','neigh','show','dev',interface],timeout=2)):
                    address=row['dst'];found.append(address+'%'+interface if ':' in address and '%' not in address else address)
            except (OSError,subprocess.SubprocessError,KeyError,ValueError):pass
    result=[]
    for address in found:
        try:
            ip=ipaddress.ip_address(address.split('%')[0])
            if not ip.is_multicast and not ip.is_unspecified and address not in result:result.append(address)
        except ValueError:pass
    return result[:8]


async def verified_usb_peers(port=2001):
    from .stadium import identity
    candidates=await asyncio.to_thread(usb_peers)
    async def check(address):
        try:return address,await identity(address,port)
        except Exception:return None
    return [r for r in await asyncio.gather(*(check(h) for h in candidates)) if r]


def usb_identity(interface):
    """Bind the network route to its physical USB serial, not the MIDI port name."""
    import hashlib
    if platform.system()=='Windows':
        from .windows_devices import usb_identity as windows_identity
        return windows_identity(interface)
    if platform.system()=='Darwin':
        tree=plistlib.loads(subprocess.check_output(['ioreg','-a','-r','-c','IOUSBHostDevice','-l'],timeout=3));matches=set()
        def contains(node):return node.get('BSD Name')==interface or any(contains(c) for c in node.get('IORegistryEntryChildren',[]))
        def visit(node):
            if 'helix stadium' in str(node.get('USB Product Name','')).lower() and contains(node):
                serial=node.get('USB Serial Number')
                if isinstance(serial,str) and serial:matches.add(hashlib.sha256(serial.encode()).hexdigest())
            for child in node.get('IORegistryEntryChildren',[]):visit(child)
        for node in tree:visit(node)
        return next(iter(matches)) if len(matches)==1 else None
    from pathlib import Path
    node=(Path('/sys/class/net')/interface/'device').resolve()
    for parent in [node,*node.parents]:
        product=parent/'product';serial=parent/'serial'
        if product.is_file() and serial.is_file() and 'helix stadium' in product.read_text().lower():return hashlib.sha256(serial.read_text().strip().encode()).hexdigest()
    return None


def advertised_addresses():
    """Read active interface addresses; Debian hostnames often resolve to loopback."""
    values=[]
    if platform.system()=='Windows':
        from .windows_devices import addresses
        values=addresses()
    elif platform.system()=='Linux':
        try:
            rows=json.loads(subprocess.check_output(['ip','-j','address','show','up'],timeout=3))
            values=[a['local'] for row in rows for a in row.get('addr_info',[]) if a.get('family') in ('inet','inet6')]
        except (OSError,ValueError,subprocess.SubprocessError):pass
    else:
        try:values=[a[4][0] for a in socket.getaddrinfo(socket.gethostname(),None,socket.AF_INET,socket.SOCK_STREAM)]
        except OSError:pass
    result=[]
    for value in values:
        try:
            ip=ipaddress.ip_address(value.split('%')[0])
            if ip.is_loopback or ip.is_unspecified or ip.is_multicast or ip.is_link_local:continue
            if ip.packed not in result:result.append(ip.packed)
        except ValueError:pass
    return result
