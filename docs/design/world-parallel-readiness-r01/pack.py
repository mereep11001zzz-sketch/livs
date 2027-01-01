import pathlib,json,base64,hashlib,zipfile,io
P=pathlib.Path('.');sha=lambda x:hashlib.sha256(x).hexdigest()
paths=['README.md','pack.py','verify_remote.py']
for d in ('climate','supply','representative','root'):
 for f in sorted((P/d).rglob('*')):
  if not f.is_file() or '__pycache__' in f.parts or f.suffix=='.pyc' or ('root' in f.parts and 'replay' in f.parts):continue
  paths.append(str(f))
paths=sorted(set(paths));out=[];buf=io.BytesIO()
with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for n in paths:
  b=(P/n).read_bytes();r=dict(path=n,bytes=len(b),sha256=sha(b));out.append(r);i=zipfile.ZipInfo(n,date_time=(2027,1,2,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
data=buf.getvalue();(P/'parallel-r01-originals.zip').write_bytes(data);a=P/'archive';a.mkdir(exist_ok=True)
parts=[]
for i in range(0,len(data),240000):
 b=data[i:i+240000];n=f'archive/parallel-r01-{i//240000+1:03}.b64';(P/n).write_bytes(base64.b64encode(b));parts.append(dict(path=n,bytes=len(b),sha256=sha(b)))
direct=[n for n in paths if (P/n).stat().st_size<240000 and not any(x in n.split('/') for x in ['sources','source','contract-original','roadmap-sources']) and n not in ['root/recovery-manifest.tsv','supply/manifest-original.tsv']]
(P/'ARCHIVE-MANIFEST.json').write_text(json.dumps(dict(archive_bytes=len(data),archive_sha256=sha(data),parts=parts),indent=2)+'\n')
(P/'PUBLICATION-MANIFEST.json').write_text(json.dumps(dict(source='7c2d902be565b7992a6c62fa9ff64110903787d0',files=out,direct=direct,notes='Large climate-cache and prior R21 restored input archives are fixed existing Git objects; restore_sources and exact hash manifests retrieve them. All current generated outputs and small source copies included.'),indent=2,ensure_ascii=False)+'\n')
print('originals',len(out),'parts',len(parts),'archive bytes',len(data),'direct',len(direct))
