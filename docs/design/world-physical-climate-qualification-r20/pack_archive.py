import pathlib,json,base64,hashlib,zipfile,io
p=pathlib.Path('.');sha=lambda b:hashlib.sha256(b).hexdigest()
names=sorted([str(f) for f in p.iterdir() if f.is_file() and f.suffix in ('.py','.md','.json','.log','.svg','.png','.txt','.npz') and f.name not in ('PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json','FINAL-VERIFICATION.json','verify-remote.log','design-index.md')]+[str(f) for d in ('parts','preflight-v1','preflight-v2','batch','batch/parts') for f in (p/d).glob('*') if f.is_file() and f.suffix in ('.py','.md','.json','.log','.svg','.png','.txt','.npz')])
files=[];buf=io.BytesIO()
with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for n in names:
  b=(p/n).read_bytes();files.append(dict(path=n,bytes=len(b),sha256=sha(b)));i=zipfile.ZipInfo(n,date_time=(2027,1,2,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
data=buf.getvalue();(p/'r20-originals.zip').write_bytes(data);a=p/'archive';a.mkdir(exist_ok=True)
parts=[]
for i in range(0,len(data),240000):
 b=data[i:i+240000];n=f'archive/r20-{i//240000+1:03}.b64';(p/n).write_bytes(base64.b64encode(b));parts.append(dict(path=n,bytes=len(b),sha256=sha(b)))
direct=[n for n in names if not n.startswith(('parts/','preflight-v1/','preflight-v2/','batch/parts/')) and not n.endswith(('.png','.npz')) and (p/n).stat().st_size<200000]
(p/'ARCHIVE-MANIFEST.json').write_text(json.dumps(dict(archive_bytes=len(data),archive_sha256=sha(data),parts=parts),indent=2)+'\n')
(p/'PUBLICATION-MANIFEST.json').write_text(json.dumps(dict(source='179052e4992d5fa68ed3f3736615f0819a7cd3b7',checkpoint='90bafe5548a404acd10bf3e280afaebbe8dd674c',order_checkpoint='56fbc3e006a4af7ac09bee89a41edb7b56347db4',first_checkpoint='86669a18680dc4d3592ba9f7d8dbfa120363dc56',column_checkpoint='9d5f8489354d82884418570acf6e76b4886b4ae8',files=files,direct=direct),indent=2)+'\n')
print(len(files),len(parts),len(data),len(direct))
