#!/usr/bin/python3
"""Install a checksum-pinned official ARM64 Codex package, including tool hosts."""
import hashlib,json,os,tarfile
from pathlib import Path


def install(archive, manifest):
    release=json.loads(Path(manifest).read_text());archive=Path(archive)
    with archive.open('rb') as stream:
        if hashlib.file_digest(stream,'sha256').hexdigest()!=release['sha256']:
            raise ValueError('Codex release checksum mismatch')
    destination=Path('/opt/codex')/release['version']
    destination.mkdir(parents=True,exist_ok=True)
    with tarfile.open(archive) as bundle:
        bundle.extractall(destination,filter='data')
    for name in ('codex','codex-code-mode-host','codex-exec-server'):
        target=destination/'bin'/name
        if not target.is_file(): raise ValueError('Official Codex package is incomplete')
        target.chmod(0o755)
        link=Path('/usr/local/bin')/name
        temporary=link.with_suffix('.new')
        temporary.unlink(missing_ok=True)
        temporary.symlink_to(target)
        os.replace(temporary,link)


if __name__=='__main__':
    import sys
    if os.geteuid()!=0 or len(sys.argv)!=3:sys.exit('Root and archive/manifest paths required')
    install(*sys.argv[1:])
    print('Official Codex package installed with tool hosts; account state preserved.')
