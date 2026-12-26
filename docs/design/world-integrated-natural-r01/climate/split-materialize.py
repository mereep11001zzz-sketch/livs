"""Split exact climate candidate file into verified bytes; combine in separate work directory without overwriting."""
import sys,json,pathlib,hashlib
sha=lambda b:hashlib.sha256(b).hexdigest()
mode=sys.argv[1]
if mode=='split':
 source=pathlib.Path(sys.argv[2]);dest=pathlib.Path(sys.argv[3]);dest.mkdir(parents=True,exist_ok=True);raw=source.read_bytes();parts=[]
 for i in range(0,len(raw),3600000):
  payload=raw[i:i+3600000];name=f'{source.name}.part{i//3600000:03d}';(dest/name).write_bytes(payload);parts.append({'name':name,'bytes':len(payload),'sha256':sha(payload)})
 j={'name':source.name,'bytes':len(raw),'sha256':sha(raw),'parts':parts};assert sha(b''.join((dest/p['name']).read_bytes() for p in parts))==j['sha256'];(dest/'climate-chunk-manifest.json').write_text(json.dumps(j,indent=2))
elif mode=='combine':
 src=pathlib.Path(sys.argv[2]);dest=pathlib.Path(sys.argv[3]);dest.mkdir(parents=True,exist_ok=True);j=json.loads((src/'climate-chunk-manifest.json').read_text());blocks=[]
 for p in j['parts']:
  raw=(src/p['name']).read_bytes();assert len(raw)==p['bytes'] and sha(raw)==p['sha256'];blocks.append(raw)
 raw=b''.join(blocks);assert len(raw)==j['bytes'] and sha(raw)==j['sha256'];f=dest/j['name'];assert not f.exists() or f.read_bytes()==raw
 if not f.exists():f.write_bytes(raw)
else: raise ValueError(mode)
