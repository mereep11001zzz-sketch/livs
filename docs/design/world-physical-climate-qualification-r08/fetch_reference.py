import hashlib,subprocess,json
from pathlib import Path
p=Path(__file__).parent
for f in json.load(open(p/'REFERENCE-INPUTS.json'))['reference_files']:
    dest=p/f['path'];dest.parent.mkdir(exist_ok=True)
    if not dest.exists():
        subprocess.run(['curl','-fLsS','--max-time','180',f['url'],'-o',str(dest)],check=True)
    b=dest.read_bytes();assert len(b)==f['bytes'] and hashlib.sha256(b).hexdigest()==f['sha256'],f['path']
    if f['upstream_git_blob']:assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==f['upstream_git_blob']
    print(f['path'],'exact')
