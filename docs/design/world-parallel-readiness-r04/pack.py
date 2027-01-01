import pathlib,json,base64,hashlib,zipfile,io,subprocess
P=pathlib.Path('.');sha=lambda x:hashlib.sha256(x).hexdigest()
paths=['README.md','pack.py','verify_remote.py'];excluded=[]
locked={r['path']:r for r in json.load(open('representative/NHANES-SOURCE-LOCK.json'))}
for d in ('climate','supply','representative','contract','root'):
 for f in sorted((P/d).rglob('*')):
  if not f.is_file() or '__pycache__' in f.parts or f.suffix=='.pyc':continue
  n=str(f)
  if n.startswith('representative/sources/'):
   r=locked[n.removeprefix('representative/')];b=f.read_bytes();assert sha(b)==r['sha256'] and len(b)==r['bytes'];excluded.append(r);continue
  paths.append(n)
for d in ('climate','supply','representative','contract'):
 for r in json.load(open(P/d/'TRACK-MANIFEST.json'))['files']:
  b=(P/d/r['path']).read_bytes();assert sha(b)==r['sha256'] and len(b)==r['bytes'],(d,r['path'])
paths=sorted(set(paths));out=[];buf=io.BytesIO()
with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for n in paths:
  b=(P/n).read_bytes();r=dict(path=n,bytes=len(b),sha256=sha(b));out.append(r);i=zipfile.ZipInfo(n,date_time=(2027,1,2,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
data=buf.getvalue();(P/'parallel-r04-originals.zip').write_bytes(data);a=P/'archive';a.mkdir(exist_ok=True)
parts=[]
for i in range(0,len(data),240000):
 b=data[i:i+240000];n=f'archive/parallel-r04-{i//240000+1:03}.b64';(P/n).write_bytes(base64.b64encode(b));parts.append(dict(path=n,bytes=len(b),sha256=sha(b)))
direct=[n for n in paths if (P/n).stat().st_size<240000 and not any(x in n.split('/') for x in ['sources','source','prior','contract-original']) and not n.endswith('.npz')]
(P/'ARCHIVE-MANIFEST.json').write_text(json.dumps(dict(archive_bytes=len(data),archive_sha256=sha(data),parts=parts),indent=2)+'\n')
(P/'PUBLICATION-MANIFEST.json').write_text(json.dumps(dict(source='49462b3b0d53b7d8e3557f9bba3500f7ed4544cf',files=out,direct=direct,external_input_originals=excluded,notes='All new R04 derived files and tests in archive; 2 unmodified public CDC datasets retrievable by exact locked SHA and acquire.py. R03 supply 5 unchanged sources and prior R01/R02/R03 fixed archives independently restored. No original overwritten.'),indent=2,ensure_ascii=False)+'\n')
names=sorted(set(direct+['PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json']+[x['path'] for x in parts]+['design-index.md']))
rows=[]
for n in names:
 b=pathlib.Path(n).read_bytes()
 try:b.decode('utf8');binary=False
 except UnicodeDecodeError:binary=True
 rows.append(dict(path=n,sha=subprocess.check_output(['git','hash-object',n],text=True).strip(),size=len(b),binary=binary))
pathlib.Path('upload-list.json').write_text(json.dumps(rows))
print('originals',len(out),'parts',len(parts),'archive bytes',len(data),'direct',len(direct),'upload',len(rows))
