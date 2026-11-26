#!/usr/bin/env python3
"""Keep the dedicated helper a BLE peripheral without reverse tablet discovery."""
import configparser
from pathlib import Path

def configure(path):
    path=Path(path)
    config=configparser.ConfigParser(strict=False);config.optionxform=str
    if path.exists():config.read(path)
    if not config.has_section('General'):config.add_section('General')
    # BlueZ 5.82 otherwise reads protected iPad GATT services and escalates
    # authentication, producing a system pairing request on every connection.
    config.set('General','ReverseServiceDiscovery','false')
    with path.open('w') as output:config.write(output)

if __name__=='__main__':configure('/etc/bluetooth/main.conf')
