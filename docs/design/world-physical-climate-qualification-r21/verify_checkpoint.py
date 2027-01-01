import pathlib,sys,json,subprocess,concurrent.futures,hashlib,base64,zipfile,io
p=pathlib.Path('.');dst=p/'readback-checkpoint';dst.mkdir(exist_ok=True);sha=lambda b:hashlib.sha256(b).hexdigest()
commit=sys.argv[1];base=f'https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/{commit}/docs/design/world-physical-climate-qualification-r21/'
m=json.load(open('checkpoint/MANIFEST.json'))
names=['checkpoint/MANIFEST.json']+[r['path'] for r in m['parts']]
def fetch(n):
 q=dst/n;q.parent.mkdir(parents=True,exist_ok=True);subprocess.run(['curl','-fLsS','--retry','3',base+n,'-o',str(q)],check=True);assert q.read_bytes()==(p/n).read_bytes(),n;return n
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
 for n in ex.map(fetch,names):print('exact',n,flush=True)
data=b''
for r in m['parts']:
 b=base64.b64decode((dst/r['path']).read_bytes(),validate=True);assert len(b)==r['bytes'] and sha(b)==r['sha256'];data+=b
assert sha(data)==m['archive_sha256']
with zipfile.ZipFile(io.BytesIO(data)) as z:
 assert sorted(z.namelist())==sorted(r['path'] for r in m['files'])
 for r in m['files']:
  b=z.read(r['path']);assert len(b)==r['bytes'] and sha(b)==r['sha256'];q=dst/'restored'/r['path'];q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b)
out=dict(commit=commit,paths=len(names),parts=len(m['parts']),originals=len(m['files']),archive_sha256=m['archive_sha256'],result='EXACT')
print(out);(p/'CHECKPOINT-VERIFICATION.json').write_text(json.dumps(out,indent=2)+'\n')
