import pathlib,subprocess,sys,json,concurrent.futures,hashlib,base64,zipfile,io
p=pathlib.Path('.');dst=p/'readback-final';dst.mkdir(exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
commit=sys.argv[1];base=f'https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/{commit}/docs/design/world-physical-climate-qualification-r21/'
pub=json.load(open('PUBLICATION-MANIFEST.json'))
manifests=['checkpoint/MANIFEST.json','mid/MANIFEST.json','ARCHIVE-MANIFEST.json']
ms=[json.load(open(n)) for n in manifests]
names=sorted(set(pub['direct']+manifests+['PUBLICATION-MANIFEST.json']+[r['path'] for m in ms for r in m['parts']]))
def fetch(n):
 q=dst/n;q.parent.mkdir(parents=True,exist_ok=True)
 subprocess.run(['curl','-fLsS','--retry','4',base+n,'-o',str(q)],check=True)
 assert q.read_bytes()==(p/n).read_bytes(),n
 return n
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
 for n in ex.map(fetch,names):print('exact',n,flush=True)
rest=dst/'restored';rest.mkdir(exist_ok=True);all_versions=0
for m in ms:
 data=b''
 for r in m['parts']:
  b=base64.b64decode((dst/r['path']).read_bytes(),validate=True);assert len(b)==r['bytes'] and sha(b)==r['sha256'];data+=b
 assert sha(data)==m['archive_sha256']
 with zipfile.ZipFile(io.BytesIO(data)) as z:
  assert sorted(z.namelist())==sorted(r['path'] for r in m['files'])
  for r in m['files']:
   b=z.read(r['path']);assert len(b)==r['bytes'] and sha(b)==r['sha256'],r['path'];q=rest/r['path'];q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b);all_versions+=1
for r in pub['files']:
 b=(rest/r['path']).read_bytes();assert len(b)==r['bytes'] and sha(b)==r['sha256'],r['path']
a=(rest/'audit-results.json').read_bytes();subprocess.run([sys.executable,'audit_r21.py'],cwd=rest,check=True);assert a==(rest/'audit-results.json').read_bytes()
v=json.loads(a);out=dict(fixed_commit=commit,fetch_paths=len(names),archives=len(ms),parts=sum(len(m['parts']) for m in ms),archived_version_checks=all_versions,current_originals=len(pub['files']),planned=v['planned'],available=v['available'],complete=v['complete'],expected_initial_refusals=v['expected_initial_refusals'],unexpected_stops=v['unexpected_stops'],unavailable=v['unavailable'],scopes=v['scopes'],result='EXACT; AUDIT_REPLAY_EXACT; MODEL_NOT_ADOPTED')
(p/'FINAL-VERIFICATION.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
