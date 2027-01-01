from pathlib import Path
import hashlib, json, concurrent.futures, subprocess, urllib.parse
commit='7c2d902be565b7992a6c62fa9ff64110903787d0'
base=f'https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/{commit}/docs/design/'
its=[]
for n in ['CONTRACT.md','INPUTS.json','GATES.json','comparison.json','annual-zone-diagnostic.json','reproduce.sh','test_r06.py','PUBLICATION-MANIFEST.json','model.py']:
    its.append(('r06-'+n,'world-physical-climate-coupled-r06/'+n))
def get(x):
    name,path=x;p=Path('source')/name
    q=subprocess.run(['curl','-fLsS','--retry','1',base+urllib.parse.quote(path),'-o',str(p)],capture_output=True,text=True)
    if q.returncode:return {'path':'docs/design/'+path,'commit':commit,'failed':True,'error':q.stderr.strip()}
    b=p.read_bytes();return {'local':str(p),'path':'docs/design/'+path,'commit':commit,'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as e:done=list(e.map(get,its))
Path('extra-source-hashes.json').write_text(json.dumps(done,ensure_ascii=False,indent=2)+'\n')
print(done)
