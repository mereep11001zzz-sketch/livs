import pathlib,hashlib,json,zipfile,base64
p=pathlib.Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
exclude={'parent.json','PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json','verify_remote.py','restore_archive.py','FINAL-VERIFICATION.json','verify-remote.log'}
files=sorted(x for x in p.iterdir() if x.is_file() and x.suffix in {'.py','.md','.txt','.json','.log','.npz','.png','.svg'} and x.name not in exclude)
records=[dict(path=x.name,bytes=x.stat().st_size,sha256=sha(x.read_bytes())) for x in files]
direct=[x['path'] for x in records if x['path'].endswith(('.py','.md','.txt','.json','.svg')) and x['bytes']<235000]
pub=dict(files=records,direct=direct,source_commit='6cda7a80e9da0937b6a925b3b38505ff78e3634a')
(p/'PUBLICATION-MANIFEST.json').write_text(json.dumps(pub,indent=2)+'\n')
(p/'archive').mkdir(exist_ok=True)
with zipfile.ZipFile(p/'r11-originals.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for f in files:z.write(f,f.name)
data=(p/'r11-originals.zip').read_bytes();parts=[]
for j,off in enumerate(range(0,len(data),240000),1):
 b=data[off:off+240000];name=f'archive/r11-{j:03}.b64';(p/name).write_bytes(base64.b64encode(b));parts.append(dict(path=name,bytes=len(b),sha256=sha(b)))
(p/'ARCHIVE-MANIFEST.json').write_text(json.dumps(dict(archive_bytes=len(data),archive_sha256=sha(data),parts=parts),indent=2)+'\n')
print('originals',len(files),'bytes',sum(x['bytes'] for x in records),'archive',len(data),'parts',len(parts),'direct',len(direct))
