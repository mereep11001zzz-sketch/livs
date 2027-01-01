import pathlib,json,base64,hashlib,zipfile,io
p=pathlib.Path('.');sha=lambda b:hashlib.sha256(b).hexdigest()
names=sorted([str(f) for f in p.iterdir() if f.is_file() and f.suffix in ('.py','.md','.json','.log','.svg','.png','.txt','.npz') and f.name not in ('PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json','FINAL-VERIFICATION.json','verify-remote.log','design-index.md')]+[str(f) for f in list(p.glob('parts/*'))+list(p.glob('cohort-parts/*')) if f.is_file()])
files=[];buf=io.BytesIO()
with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for n in names:
  b=(p/n).read_bytes();files.append(dict(path=n,bytes=len(b),sha256=sha(b)));i=zipfile.ZipInfo(n,date_time=(2027,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
data=buf.getvalue();(p/'r19-originals.zip').write_bytes(data);a=p/'archive';a.mkdir(exist_ok=True)
parts=[]
for i in range(0,len(data),240000):
 b=data[i:i+240000];n=f'archive/r19-{i//240000+1:03}.b64';(p/n).write_bytes(base64.b64encode(b));parts.append(dict(path=n,bytes=len(b),sha256=sha(b)))
direct=[n for n in names if not n.startswith(('parts/','cohort-parts/')) and not n.endswith(('.png','.npz')) and (p/n).stat().st_size<200000]
(p/'ARCHIVE-MANIFEST.json').write_text(json.dumps(dict(archive_bytes=len(data),archive_sha256=sha(data),parts=parts),indent=2)+'\n')
(p/'PUBLICATION-MANIFEST.json').write_text(json.dumps(dict(source='641f8c42d49abcdad5fb09bd2d574907caf80d8c',checkpoint='1478756d1e90da159577fb9b457c95f1f0f28be8',first_checkpoint='5b31e89cf0f766b8a8c66e6206c3b27d7efcd20a',files=files,direct=direct),indent=2)+'\n')
print(len(files),len(parts),len(data),len(direct))
