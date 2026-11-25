"""Copy public installed-distribution license texts, never runtime state."""
from pathlib import Path
import importlib.metadata,sys,sysconfig
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
index=['PedalBridge third-party notices\n']
for dist in sorted(importlib.metadata.distributions(),key=lambda d:d.metadata.get('Name','')):
 name=dist.metadata.get('Name','unknown');version=dist.version
 index.append(f'{name} {version}: {dist.metadata.get("License-Expression",dist.metadata.get("License","See bundled license text"))}\n')
 for entry in dist.files or []:
  p=Path(str(entry));lower=p.name.lower()
  if any(word in lower for word in ('license','copying','notice')) and ('.dist-info' in str(p) or 'licenses' in p.parts):
   source=Path(dist.locate_file(entry))
   if source.is_file() and source.stat().st_size<1024*1024:
    target=out/name/p.name;target.parent.mkdir(exist_ok=True);target.write_bytes(source.read_bytes())
for source in [Path(sys.base_prefix)/'LICENSE.txt',Path(sysconfig.get_path('stdlib'))/'LICENSE.txt',Path(sys.base_prefix)/'Resources/English.lproj/License.rtf']:
 if source.is_file():(out/('Python-'+source.name)).write_bytes(source.read_bytes())
(out/'INDEX.txt').write_text('\n'.join(index))

root=Path(__file__).resolve().parents[1]
(out/'pyquadcortex-MIT.txt').write_bytes((root/'third_party/pyquadcortex/LICENSE').read_bytes())
(out/'pyquadcortex-UPSTREAM.md').write_bytes((root/'third_party/UPSTREAM.md').read_bytes())
