"""Content-addressed final archive, all inputs/outputs plus original profiles."""
import pathlib,json,base64,hashlib,zipfile,io
p=pathlib.Path('.');sha=lambda b:hashlib.sha256(b).hexdigest()
# Direct text source and audit are also visible in GitHub; originals preserved in archive.
names=sorted([str(f) for f in p.iterdir() if f.is_file() and f.suffix in ('.py','.md','.json','.log','.svg','.png','.txt') and f.name not in ('PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json','FINAL-VERIFICATION.json','verify-remote.log','design-index.md')]+[str(f) for f in p.glob('parts/*') if f.is_file()])
files=[];mem=io.BytesIO()
with zipfile.ZipFile(mem,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for n in names:
  b=(p/n).read_bytes();files.append(dict(path=n,bytes=len(b),sha256=sha(b)));info=zipfile.ZipInfo(n,date_time=(2027,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,b)
data=mem.getvalue();(p/'r18-originals.zip').write_bytes(data);a=p/'archive';a.mkdir(exist_ok=True)
parts=[]
for i in range(0,len(data),240000):
 b=data[i:i+240000];n=f'archive/r18-{i//240000+1:03}.b64';(p/n).write_bytes(base64.b64encode(b));parts.append(dict(path=n,bytes=len(b),sha256=sha(b)))
direct=[n for n in names if not n.startswith('parts/') and not n.endswith('.png') and (p/n).stat().st_size<200000]
(p/'ARCHIVE-MANIFEST.json').write_text(json.dumps(dict(archive_bytes=len(data),archive_sha256=sha(data),parts=parts),indent=2)+'\n')
(p/'PUBLICATION-MANIFEST.json').write_text(json.dumps(dict(source='a5e0e3264912a794d81fa468351064ff7716861f',checkpoint='a073314e2aa43dcf4a755b0bd7410c5dae9f52cf',files=files,direct=direct),indent=2)+'\n')
print(len(files),len(parts),len(data),len(direct))
