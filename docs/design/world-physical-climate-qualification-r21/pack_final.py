import pathlib,json,base64,hashlib,zipfile,io
p=pathlib.Path('.');sha=lambda b:hashlib.sha256(b).hexdigest()
prior={}
for mf in ['checkpoint/MANIFEST.json','mid/MANIFEST.json']:
 for r in json.load(open(mf))['files']:prior[r['path']]=r
excluded={'PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json','FINAL-VERIFICATION.json','verify-remote.log','design-index.md','current-design-index.md','recovery-manifest.tsv','decision.md','foundations.md','inputs.md','w142.md','production-dag.json'}
names=sorted([str(f) for f in p.iterdir() if f.is_file() and f.suffix in ('.py','.md','.json','.log','.svg','.png','.txt','.npz') and f.name not in excluded]+[str(f) for d in ('parts','roadmap-evidence') for f in (p/d).glob('*') if f.is_file() and f.suffix in ('.py','.md','.json','.log','.svg','.png','.txt','.npz','.tsv')])
files=[];delta=[];buf=io.BytesIO()
with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for n in names:
  b=(p/n).read_bytes();r=dict(path=n,bytes=len(b),sha256=sha(b));files.append(r)
  if n in prior and prior[n]['sha256']==r['sha256']:continue
  i=zipfile.ZipInfo(n,date_time=(2027,1,2,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b);delta.append(r)
data=buf.getvalue();(p/'r21-final-delta.zip').write_bytes(data);a=p/'archive';a.mkdir(exist_ok=True)
parts=[]
for i in range(0,len(data),240000):
 b=data[i:i+240000];n=f'archive/r21-{i//240000+1:03}.b64';(p/n).write_bytes(base64.b64encode(b));parts.append(dict(path=n,bytes=len(b),sha256=sha(b)))
direct=[n for n in names if not n.startswith(('parts/','roadmap-evidence/')) and not n.endswith(('.png','.npz')) and (p/n).stat().st_size<190000]
(p/'ARCHIVE-MANIFEST.json').write_text(json.dumps(dict(archive_bytes=len(data),archive_sha256=sha(data),parts=parts,files=delta),indent=2)+'\n')
(p/'PUBLICATION-MANIFEST.json').write_text(json.dumps(dict(source='6a8cab3c2d0afbf256ea5150c1b2344a59d3b1e4',checkpoint='c86ec814fd5edc8d82e599eb84af7a4b3f2a2af1',midpoint='95887eea8c99594be3e05a1256a8aff28131ad32',files=files,direct=direct),indent=2)+'\n')
print('final originals',len(files),'new/changed originals',len(delta),'archive parts',len(parts),'bytes',len(data),'direct',len(direct))
