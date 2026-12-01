"""Display name only: never rename a pedal or change the computer's network."""
import json,pathlib,socket
from .security import private_write

def validate_name(value):
    if not isinstance(value,str):raise ValueError('Enter a PedalBridge name.')
    value=value.strip()
    if not 1<=len(value)<=40 or any(ord(c)<32 or ord(c)==127 for c in value):raise ValueError('Use 1–40 letters, numbers or ordinary characters for the name.')
    return value

def get_name(identity):
    try:return validate_name(json.loads((identity.directory/'helper-name.json').read_text())['name'])
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        return ('PedalBridge '+identity.pin[:4].upper() if pathlib.Path('/etc/pedalbridge-appliance-image').exists() else socket.gethostname().split('.')[0][:40])

def set_name(identity,value):
    value=validate_name(value);private_write(identity.directory/'helper-name.json',json.dumps({'name':value}).encode());return value
