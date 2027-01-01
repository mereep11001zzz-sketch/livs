import pathlib,json,base64,hashlib,zipfile,io,subprocess,os
P=pathlib.Path('.');sha=lambda x:hashlib.sha256(x).hexdigest()
paths=['README.md','pack.py','verify_remote.py']
for d in ('climate','supply','representative','contract','root'):
 for f in sorted((P/d).rglob('*')):
  if not f.is_file() or '__pycache__' in f.parts or f.suffix in ('.pyc','.blend1') or f.name.endswith(('-wal','-shm')):continue
  if str(f)=='root/repo-tree.json':continue
  paths.append(str(f))
for d in ('climate','supply','representative','contract'):
 for r in json.load(open(P/d/'TRACK-MANIFEST.json'))['files']:
  b=(P/d/r['path']).read_bytes();assert sha(b)==r['sha256'] and len(b)==r['bytes'],(d,r['path'])
paths=sorted(set(paths));out=[];buf=io.BytesIO()
with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for n in paths:
  b=(P/n).read_bytes();mode='100755' if os.access(P/n,os.X_OK) else '100644';r=dict(path=n,bytes=len(b),sha256=sha(b),mode=mode);out.append(r);i=zipfile.ZipInfo(n,date_time=(2027,1,2,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=(int(mode,8)<<16);z.writestr(i,b)
data=buf.getvalue();(P/'parallel-r06-originals.zip').write_bytes(data);a=P/'archive';a.mkdir(exist_ok=True)
parts=[]
for i in range(0,len(data),240000):
 b=data[i:i+240000];n=f'archive/parallel-r06-{i//240000+1:03}.b64';(P/n).write_bytes(base64.b64encode(b));parts.append(dict(path=n,bytes=len(b),sha256=sha(b)))
direct=[n for n in paths if (P/n).stat().st_size<=240000 and not any(x in n.split('/') for x in ['sources','source','prior','contract-original','ledger05','engine-source','w142']) and not n.endswith(('.npz','.ppm'))]
(P/'ARCHIVE-MANIFEST.json').write_text(json.dumps(dict(archive_bytes=len(data),archive_sha256=sha(data),parts=parts),indent=2)+'\n')
(P/'PUBLICATION-MANIFEST.json').write_text(json.dumps(dict(source='b62db96d7dc31963cdf2af8c50c0469c21696ab7',files=out,direct=direct,notes='All R06 newly authored results and complete native engine source copies archived. Full prior repository tree (read-only API metadata, not new original) excluded; exact fixed engine entries in ENGINE-TREE-EXTRACT.json with Git blob SHA; full tree retrievable at fixed prior commit. No external raw source added. R01–R05 originals separately fixed. Linux diagnostic binary not production.'),indent=2,ensure_ascii=False)+'\n')
names=sorted(set(direct+['PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json']+[x['path'] for x in parts]+['design-index.md']))
rows=[]
for n in names:
 b=pathlib.Path(n).read_bytes()
 try:b.decode('utf8');binary=False
 except UnicodeDecodeError:binary=True
 rows.append(dict(path=n,sha=subprocess.check_output(['git','hash-object',n],text=True).strip(),size=len(b),binary=binary,mode='100755' if os.access(n,os.X_OK) else '100644'))
pathlib.Path('upload-list.json').write_text(json.dumps(rows))
print('originals',len(out),'parts',len(parts),'archive bytes',len(data),'direct',len(direct),'upload',len(rows))
