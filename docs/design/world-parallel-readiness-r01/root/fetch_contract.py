import csv, pathlib, urllib.parse, subprocess, hashlib, concurrent.futures, json
P=pathlib.Path('.'); source='7c2d902be565b7992a6c62fa9ff64110903787d0'
files=list(csv.DictReader(open('recovery-manifest.tsv'),delimiter='\t'))
sel=[r for r in files if r['source']=='archive_extracted:LIVS-統合規格補完R01.zip']
base='https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/'+source+'/docs/design/world-design-recovery-2027-01-01/'
def fetch(r):
 q=P/'contract-original'/r['original_name'];q.parent.mkdir(parents=True,exist_ok=True)
 subprocess.run(['curl','-fLsS','--retry','3',base+urllib.parse.quote(r['repository_path']),'-o',str(q)],check=True)
 b=q.read_bytes();assert len(b)==int(r['bytes']) and hashlib.sha256(b).hexdigest()==r['sha256']
 return {k:r[k] for k in ['original_name','repository_path','bytes','sha256']}
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
 out=list(ex.map(fetch,sel))
(P/'CONTRACT-SOURCE-CHECK.json').write_text(json.dumps({'commit':source,'verified':len(out),'files':out},indent=2,ensure_ascii=False)+'\n')
print('EXACT',len(out))
