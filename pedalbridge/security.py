"""Local pairing identity. Secrets never appear in logs or Bonjour records."""
from pathlib import Path
import datetime, hashlib, json, os, secrets, ssl
from urllib.parse import urlencode
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID


def private_write(path, data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    temporary=path.with_suffix(path.suffix+'.new')
    fd=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
    with os.fdopen(fd,'wb') as out: out.write(data);out.flush();os.fsync(out.fileno())
    os.replace(temporary,path)


class Identity:
    def __init__(self, directory):
        self.directory=Path(directory);self.directory.mkdir(parents=True,exist_ok=True,mode=0o700);os.chmod(self.directory,0o700)
        key_path=self.directory/'identity.key';cert_path=self.directory/'identity.pem';token_path=self.directory/'pairing.json'
        if not key_path.exists() and not cert_path.exists():
            key=ec.generate_private_key(ec.SECP256R1());now=datetime.datetime.now(datetime.timezone.utc)
            name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'PedalBridge')])
            cert=(x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(minutes=5)).not_valid_after(now+datetime.timedelta(days=3650)).add_extension(x509.BasicConstraints(ca=False,path_length=None),critical=True).sign(key,hashes.SHA256()))
            private_write(key_path,key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
            private_write(cert_path,cert.public_bytes(serialization.Encoding.PEM))
        if not token_path.exists(): private_write(token_path,json.dumps({'token':secrets.token_urlsafe(32)}).encode())
        self.token=json.loads(token_path.read_text())['token']
        cert=x509.load_pem_x509_certificate(cert_path.read_bytes());self.pin=cert.fingerprint(hashes.SHA256()).hex()
        self.tls=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);self.tls.minimum_version=ssl.TLSVersion.TLSv1_2
        self.tls.load_cert_chain(cert_path,key_path)

    def link(self,host,port):
        return 'pedalbridge://pair?'+urlencode(dict(host=host,port=port,pin=self.pin,token=self.token))
