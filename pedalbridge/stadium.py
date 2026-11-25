"""Bounded, read-only Stadium identity probe; editor payloads are relayed unchanged.
Protocol research credited to StadiumPad and Vheissu/helix-stadium-tools.
"""
import asyncio, hashlib, struct
import msgpack
import zmq, zmq.asyncio


def osc_string(s):
    b=s.encode()+b'\0';return b+b'\0'*((-len(b))%4)


def decode_osc(data):
    if len(data)>1024*1024: raise ValueError('Oversized Stadium identity reply')
    offset=0
    def string():
        nonlocal offset
        end=data.index(0,offset);value=data[offset:end].decode();offset=(end+4)&~3;return value
    address=string();tags=string();values=[]
    if not tags.startswith(','):raise ValueError('Invalid OSC reply')
    for tag in tags[1:]:
        if tag=='i':values.append(struct.unpack_from('>i',data,offset)[0]);offset+=4
        elif tag=='s':values.append(string())
        elif tag=='b':
            n=struct.unpack_from('>I',data,offset)[0];offset+=4
            if n>len(data)-offset:raise ValueError('Truncated OSC blob')
            values.append(data[offset:offset+n]);offset=(offset+n+3)&~3
        else:raise ValueError('Unexpected identity reply type')
    if offset!=len(data):raise ValueError('Trailing OSC bytes')
    return address,values


def unpack(data):
    body=data[8:] if data[:8] in (b'lavppgsm',b'slvppgsm',b'_sbepgsm') else data
    return fourcc(msgpack.unpackb(body,raw=False,strict_map_key=False))


def fourcc(value):
    if isinstance(value,dict):
        result={}
        for k,v in value.items():
            if type(k) is int and 0<=k<=0xffffffff:
                raw=k.to_bytes(4,'big');k=raw.decode('ascii') if all(32<=x<=126 for x in raw) else str(k)
            if k in result:raise ValueError('Duplicate native key')
            result[k]=fourcc(v)
        return result
    if isinstance(value,list):return [fourcc(v) for v in value]
    return value


async def identity(host,port):
    socket=zmq.asyncio.Context.instance().socket(zmq.DEALER);socket.setsockopt(zmq.LINGER,0);socket.setsockopt(zmq.MAXMSGSIZE,1024*1024)
    try:
        socket.setsockopt(zmq.IPV6,1)
        endpoint=f'[{host}]' if ':' in host else host
        socket.connect(f'tcp://{endpoint}:{port+1}');request=1
        await socket.send(osc_string('/ProductInfoGet')+osc_string(',i')+struct.pack('>i',request))
        frames=await asyncio.wait_for(socket.recv_multipart(),4)
        if len(frames)!=1:raise ValueError('Unexpected Stadium reply envelope')
        address,values=decode_osc(frames[0])
        if address!='/getProductInfo' or len(values)<2 or values[0]!=request or not isinstance(values[1],bytes):raise ValueError('Stadium identity was not confirmed')
        product=unpack(values[1])
        serial=product['host']['snum'].strip()
        if not isinstance(serial,str) or not serial:raise ValueError('Stadium serial is unavailable')
        return hashlib.sha256(serial.encode()).hexdigest()
    finally:socket.close()

async def midi_settings(host,port):
    socket=zmq.asyncio.Context.instance().socket(zmq.DEALER);socket.setsockopt(zmq.LINGER,0);socket.setsockopt(zmq.MAXMSGSIZE,1024*1024)
    try:
        socket.setsockopt(zmq.IPV6,1)
        endpoint=f'[{host}]' if ':' in host else host
        socket.connect(f'tcp://{endpoint}:{port+1}')
        await socket.send(osc_string('/MatchingPropertyValuesGet')+osc_string(',is')+struct.pack('>i',1)+osc_string('global.midi.*'))
        frames=await asyncio.wait_for(socket.recv_multipart(),4)
        if len(frames)!=1:raise ValueError('Invalid MIDI property reply')
        address,v=decode_osc(frames[0])
        if address!='/getMatchingPropertyValues' or len(v)<3 or v[0]!=1 or not isinstance(v[2],bytes):raise ValueError('MIDI properties unconfirmed')
        value=unpack(v[2]);rows=value['vals'];result={}
        for row in rows:
            if row['key_'] in result:raise ValueError('Duplicate MIDI property')
            result[row['key_']]=row['val_']
        return result
    finally:socket.close()
