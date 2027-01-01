import pathlib,hashlib,json,zipfile,base64
p=pathlib.Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
exclude={'design-index.md','parent.json','PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json','verify_remote.py','restore_archive.py','FINAL-VERIFICATION.json','verify-remote.log','column-profiles.npz','all-column-profiles.npz','r16-originals.zip'}
files=sorted(x for x in p.iterdir() if x.is_file() and x.suffix in {'.py','.md','.txt','.json','.log','.npz','.png','.svg','.csv','.jsonl','.js','.f90','.F'} and x.name not in exclude)
d=json.load(open(p/'disconnect-checkpoint.json'));missing={x['key'] for x in d['interrupted_or_not_started']}
for k in sorted(missing):
 j=int(k[-3:]);folder='column-parts' if j<51 else 'joint-parts' if j<61 else 'collision-free-parts'
 for ext in ('.json','.npz'):
  f=p/folder/(k+ext);assert f.exists(),f;files.append(f)
records=[dict(path=str(x.relative_to(p)),bytes=x.stat().st_size,sha256=sha(x.read_bytes())) for x in files]
direct=[x['path'] for x in records if '/' not in x['path'] and x['path'].endswith(('.py','.md','.txt','.json','.svg','.csv','.jsonl','.js','.f90','.F')) and x['bytes']<235000]
pub=dict(files=records,direct=direct,source_commit='233dfaf8f912073a245451251edc3166c1601e69',checkpoint_commit='99d24a8cf79583e266a6da755199b0f7921fb315',checkpoint_path='checkpoint56',combined_profile_sha256=sha((p/'all-column-profiles.npz').read_bytes()),complete_cases=66)
(p/'PUBLICATION-MANIFEST.json').write_text(json.dumps(pub,indent=2)+'\n')
(p/'archive').mkdir(exist_ok=True)
with zipfile.ZipFile(p/'r16-originals.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for f in files:z.write(f,str(f.relative_to(p)))
data=(p/'r16-originals.zip').read_bytes();parts=[]
for j,off in enumerate(range(0,len(data),240000),1):
 b=data[off:off+240000];name=f'archive/r16-{j:03}.b64';(p/name).write_bytes(base64.b64encode(b));parts.append(dict(path=name,bytes=len(b),sha256=sha(b)))
(p/'ARCHIVE-MANIFEST.json').write_text(json.dumps(dict(archive_bytes=len(data),archive_sha256=sha(data),parts=parts),indent=2)+'\n')
print('completion originals',len(files),'bytes',sum(x['bytes'] for x in records),'archive',len(data),'parts',len(parts),'direct',len(direct),'checkpoint cases 56')
