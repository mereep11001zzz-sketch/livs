import csv,json,hashlib,urllib.parse,subprocess,concurrent.futures,pathlib
commit='7c2d902be565b7992a6c62fa9ff64110903787d0'
base=f'https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/{commit}/docs/design/world-design-recovery-2027-01-01/'
rows=list(csv.DictReader(open('source/recovery-manifest.tsv'),delimiter='\t'))
target=['workspace/livs-history-society-r05/geo-177-crosswalk.tsv',
'workspace/livs-minashiro-south-r02/N08-geography-design-r02.npz',
'workspace/livs-climate-food-365-r01/revised-drainage-topology.npz',
'workspace/livs-physical-climate-r01/BASE-monthly.npz',
'workspace/livs-minashiro-south-r02/island-drainage-design.tsv',
'workspace/livs-time-adopted-r01/standard.json']
args=[r for r in rows if r['repository_path'] in target];assert len(args)==len(target)
def get(r):
 k=r['repository_path']; f=pathlib.Path('../climate-cache')/k;f.parent.mkdir(parents=True,exist_ok=True)
 if not f.exists():subprocess.run(['curl','-fLsS','--retry','2',base+urllib.parse.quote(k),'-o',str(f)],check=True)
 b=f.read_bytes();h=hashlib.sha256(b).hexdigest()
 assert h==r['sha256'] and len(b)==int(r['bytes'])
 return {'local':str(f),'path':'docs/design/world-design-recovery-2027-01-01/'+k,'commit':commit,'sha256':h,'bytes':len(b),'manifest_matched':True}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as e:out=list(e.map(get,args))
pathlib.Path('geometry-source-hashes.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('exact',len(out),sum(x['bytes'] for x in out))
