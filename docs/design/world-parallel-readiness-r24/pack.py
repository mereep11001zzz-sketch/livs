"""Pack exact original R24 work products and provide a content-addressed recovery index."""
import pathlib,json,base64,hashlib,zipfile,io,subprocess,os
P=pathlib.Path(__file__).resolve().parent;os.chdir(P)
sha=lambda x:hashlib.sha256(x).hexdigest()
tracks=('climate','supply','body','contract','cpu-ai','cpu-render','cpu-physics')
paths=['README.md','pack.py','verify_remote.py','remote-replay-all.sh','reconstruct_connector.py','design-index.md','finalize_verification.py']
for d in (*tracks,'root'):
 for f in sorted((P/d).rglob('*')):
  n=f.relative_to(P)
  if not f.is_file() or f.is_symlink() or '__pycache__' in n.parts or 'prior-r07-readonly' in n.parts or 'results-replay' in n.parts or f.suffix in ('.pyc','.blend1') or f.name.endswith(('-wal','-shm')):continue
  paths.append(str(n))
for d in tracks:
 f=P/d/'TRACK-MANIFEST.json'
 m=json.loads(f.read_text()); 
 for r in m['files']:
  assert str(pathlib.Path(d)/r['path']) in paths,(d,r['path'],'manifest file not in archive')
  b=(P/d/r['path']).read_bytes()
  assert sha(b)==r['sha256'] and len(b)==r.get('bytes',r.get('size')),(d,r['path'])
paths+=['status/'+f.name for f in sorted((P/'status').iterdir()) if f.is_file()];paths=sorted(set(paths))
# Content-addressed zip members eliminate repeated evidence bytes while retaining every original path/mode.
out=[];buf=io.BytesIO();seen=set()
with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for n in paths:
  b=(P/n).read_bytes();mode='100755' if os.access(P/n,os.X_OK) else '100644';h=sha(b);key='objects/'+h
  out.append(dict(path=n,bytes=len(b),sha256=h,mode=mode,member=key))
  if key in seen:continue
  seen.add(key);i=zipfile.ZipInfo(key,date_time=(2027,1,2,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
data=buf.getvalue();(P/'parallel-r24-originals.zip').write_bytes(data);a=P/'archive';a.mkdir(exist_ok=True)
parts=[]
for i in range(0,len(data),480000):
 b=data[i:i+480000];n=f'archive/parallel-r24-{i//480000+1:03}.b64';(P/n).write_bytes(base64.b64encode(b));parts.append(dict(path=n,bytes=len(b),sha256=sha(b)))
# Direct navigation for code/summary; archive covers every artifact and intermediate original.
direct=[n for n in paths if n in ('README.md','pack.py','verify_remote.py','remote-replay-all.sh','reconstruct_connector.py','status/draw_roadmap.py','status/LIVS-R24-roadmap.png','status/R24-native-scene.png','status/draw_scene.py','status/R24-physical-contact.png','status/draw_contact.py','status/R24-native-performance.png','status/draw_perf.py','status/R24-dynamic-route.png','status/draw_route.py','status/R24-body-continuity.png','status/draw_body.py') or (n.startswith('status/') and (P/n).stat().st_size<=600000) or (n.startswith('root/') and (P/n).stat().st_size<=240000) or (n.split('/')[0] in tracks and len(n.split('/'))==2 and ((n.endswith(('.md','.py','.sh','.cpp','.h','.png')) or pathlib.Path(n).name in ('TRACK-SUMMARY.json','TRACK-MANIFEST.json','SOURCE-LOCK.json','INPUT-LOCK.json','REPLAY.json','TEST-RESULTS.json','FINAL-VERIFICATION.json','SOURCE-PROVENANCE.json','W142-NATIVE-REPLAY.json','RESULT.json')) and (P/n).stat().st_size<=240000)) or n in ('root/CROSS-VERIFY.json','root/DECISION-CONTRACT.md','root/CLOCK-ORACLE.json','root/clock_oracle.py','root/prior_lock.py','root/cross_verify.py','contract/TRACK-MANIFEST.json','cpu-physics/results/RESULT.json','cpu-physics/results/NATIVE-PROFILES-RESULT.json','cpu-physics/results/TIMING.json','cpu-physics/results/CARRY-RESULT.json','cpu-physics/results/FEEDBACK-RESULT.json','root/CROSS-CARRY.json')]
(P/'ARCHIVE-MANIFEST.json').write_text(json.dumps(dict(archive_bytes=len(data),archive_sha256=sha(data),unique_objects=len(seen),parts=parts),indent=2)+'\n')
(P/'PUBLICATION-MANIFEST.json').write_text(json.dumps(dict(source='6dd79716bfa87c0b4186ead984e9fd79b2e68a7a',files=out,direct=direct,notes='All R24 work product original paths retained with deduplicated objects; earlier frozen originals are not republished; CPU diagnostics not product.'),indent=2,ensure_ascii=False)+'\n')
names=sorted(set(direct+['PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json']+[x['path'] for x in parts]+['design-index.md']))
rows=[]
for n in names:
 b=pathlib.Path(n).read_bytes()
 try:b.decode('utf8');binary=False
 except UnicodeDecodeError:binary=True
 rows.append(dict(path=n,sha=subprocess.check_output(['git','hash-object',n],text=True).strip(),size=len(b),binary=binary,mode='100755' if os.access(n,os.X_OK) else '100644'))
pathlib.Path('upload-list.json').write_text(json.dumps(rows))
print('originals',len(out),'unique',len(seen),'parts',len(parts),'archive bytes',len(data),'direct',len(direct),'upload',len(rows))
