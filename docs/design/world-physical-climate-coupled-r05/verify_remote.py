"""Fetch every named artifact from a fixed commit and compare byte hashes to local originals."""
import sys,hashlib,pathlib,urllib.request,urllib.parse,concurrent.futures,json,time,zipfile,base64,io
root=pathlib.Path(__file__).resolve().parent
commit=sys.argv[1]; manifest=json.loads((root/sys.argv[2]).read_text())
base=f'https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/{commit}/docs/design/world-physical-climate-coupled-r05/'
def fetch(row):
 p=row['path'];url=base+urllib.parse.quote(p)
 for _ in range(4):
    try:
      b=urllib.request.urlopen(url,timeout=60).read();break
    except Exception as e:
      err=e;time.sleep(1)
 else:raise err
 sha=hashlib.sha256(b).hexdigest()
 assert sha==row['sha256'] and len(b)==row['bytes'],(p,sha,len(b),row)
 return p,b
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex: remote=dict(ex.map(fetch,manifest['files']))
for mf,data in remote.items():
 if not mf.startswith('artifacts-'):continue
 doc=json.loads(data)
 for record in doc['files']:
  b=b''.join(base64.b64decode(remote[p]) for p in record['parts'])
  assert len(b)==record['bytes'] and hashlib.sha256(b).hexdigest()==record['sha256']
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   assert z.testzip() is None
   for member in doc['members']:
    bb=z.read(member['name']);assert len(bb)==member['bytes'] and hashlib.sha256(bb).hexdigest()==member['sha256'],member
print(json.dumps({'fixed_commit':commit,'remote_files_byte_exact':len(remote),'bundles':sum(p.startswith('artifacts-') for p in remote),'all_member_sha256_match':True},indent=2))
