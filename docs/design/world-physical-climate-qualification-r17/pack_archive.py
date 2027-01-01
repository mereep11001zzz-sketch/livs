import pathlib,hashlib,json,zipfile,base64
p=pathlib.Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
exclude={'design-index.md','parent.json','PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json','verify_remote.py','restore_archive.py','FINAL-VERIFICATION.json','verify-remote.log','column-profiles.npz','all-column-profiles.npz','r17-originals.zip'}
files=sorted(x for x in p.iterdir() if x.is_file() and x.suffix in {'.py','.md','.txt','.json','.log','.npz','.png','.svg','.csv','.jsonl','.js','.f90','.F'} and x.name not in exclude)
for ext in ('.json','.npz'):
 f=p/'replay-parts'/('case-029'+ext);assert f.exists(),f;files.append(f)
records=[dict(path=str(x.relative_to(p)),bytes=x.stat().st_size,sha256=sha(x.read_bytes())) for x in files]
direct=[x['path'] for x in records if '/' not in x['path'] and x['path'].endswith(('.py','.md','.txt','.json','.svg','.csv','.jsonl','.js','.f90','.F')) and x['bytes']<235000]
pub=dict(files=records,direct=direct,source_commit='842488efe8abb32afbe432ba2688865c7630c1a5',checkpoint_commit='f1e36cc394dd2f8004ed965f726fec0c9aab56c4',checkpoint_path='checkpoint29',combined_profile_sha256=sha((p/'all-column-profiles.npz').read_bytes()),complete_cases=30)
(p/'PUBLICATION-MANIFEST.json').write_text(json.dumps(pub,indent=2)+'\n')
(p/'archive').mkdir(exist_ok=True)
with zipfile.ZipFile(p/'r17-originals.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for f in files:z.write(f,str(f.relative_to(p)))
data=(p/'r17-originals.zip').read_bytes();parts=[]
for j,off in enumerate(range(0,len(data),240000),1):
 b=data[off:off+240000];name=f'archive/r17-{j:03}.b64';(p/name).write_bytes(base64.b64encode(b));parts.append(dict(path=name,bytes=len(b),sha256=sha(b)))
(p/'ARCHIVE-MANIFEST.json').write_text(json.dumps(dict(archive_bytes=len(data),archive_sha256=sha(data),parts=parts),indent=2)+'\n')
print('completion originals',len(files),'bytes',sum(x['bytes'] for x in records),'archive',len(data),'parts',len(parts),'direct',len(direct),'checkpoint cases 29')
