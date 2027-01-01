import pathlib,hashlib,json,zipfile,base64
p=pathlib.Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
exclude={'ice_equilibrium.py','PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json','verify_remote.py','restore_archive.py','FINAL-VERIFICATION.json'}
files=sorted([x for x in p.iterdir() if x.is_file() and x.suffix in {'.py','.f90','.sh','.md','.txt','.json','.log','.npz','.png','.svg'} and x.name not in exclude]+list((p/'wrf-inputs').glob('*.txt'))+list((p/'wrf-stdout').glob('*.txt')))
records=[dict(path=str(x.relative_to(p)),bytes=x.stat().st_size,sha256=sha(x.read_bytes())) for x in files]
# direct human-readable source, reports and plots; raw all files in archive
direct=[x['path'] for x in records if '/' not in x['path'] and x['path'].endswith(('.py','.f90','.sh','.md','.txt','.json','.svg'))]
pub=dict(files=records,direct=direct,source_commit='373477a2c94a07868a3a650408cbf59b5f38d8a9')
(p/'PUBLICATION-MANIFEST.json').write_text(json.dumps(pub,indent=2)+'\n')
(p/'archive').mkdir(exist_ok=True)
with zipfile.ZipFile(p/'r10-originals.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as zip:
 for f in files:zip.write(f,str(f.relative_to(p)))
data=(p/'r10-originals.zip').read_bytes();parts=[]
for j,off in enumerate(range(0,len(data),240000),1):
 b=data[off:off+240000];name=f'archive/r10-{j:03}.b64';(p/name).write_bytes(base64.b64encode(b));parts.append(dict(path=name,bytes=len(b),sha256=sha(b)))
(p/'ARCHIVE-MANIFEST.json').write_text(json.dumps(dict(archive_bytes=len(data),archive_sha256=sha(data),parts=parts),indent=2)+'\n')
print('originals',len(files),'bytes',sum(x['bytes'] for x in records),'archive',len(data),'parts',len(parts),'direct',len(direct))
