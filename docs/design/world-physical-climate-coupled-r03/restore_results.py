"""Reconstruct exact artifact files from checked-in JSON base64 chunk files."""
import base64,hashlib,json,pathlib,sys
root=pathlib.Path(__file__).parent
out=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else root/'restored'
out.mkdir(parents=True,exist_ok=True)
for mf in sorted(root.glob('artifacts-*.json')):
    for r in json.loads(mf.read_text())['files']:
        data=b''.join(base64.b64decode((root/p).read_text()) for p in r['parts'])
        assert len(data)==r['bytes'] and hashlib.sha256(data).hexdigest()==r['sha256'],r['name']
        p=out/r['name'];p.write_bytes(data);print(p,len(data))
