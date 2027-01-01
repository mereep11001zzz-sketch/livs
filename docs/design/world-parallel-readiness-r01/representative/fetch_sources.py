from pathlib import Path
import csv,hashlib,urllib.parse,subprocess,json,concurrent.futures
commit='7c2d902be565b7992a6c62fa9ff64110903787d0'
base='https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/'+commit+'/docs/design/world-design-recovery-2027-01-01/'
required=['furniture-placement.tsv','unbound-placement.tsv','fixture-types.tsv','fixture-parts.tsv','rooms.tsv','room-door-input.tsv','alternative-home.tsv','person-input.tsv','plan-input.tsv','action-inputs.tsv','gap-readiness.tsv','work-packs.md','asset-inputs.md','source/district.json','source/fixtures.json','source/room-bridge.json','source/w133-dining.md','source/prior/breakfast.json','source/life-fixture.json','source/life-results.json','source/planned-schedule.csv','source/schedule.csv','source/final-states.json','source/prior/production-reference-routing.tsv','source/prior/chapter-cases.tsv','source-index.json','audit-summary.json','decisions.md']
r={x['original_name']:x for x in csv.DictReader(open('../../r21/work/recovery-manifest.tsv'),delimiter='\t') if x['source']=='archive_extracted:LIVS-代表実証不足入力R01.zip'}
def fetch(n):
 x=r[n]; p=Path('source')/n; p.parent.mkdir(parents=True,exist_ok=True)
 u=base+urllib.parse.quote(x['repository_path'])
 subprocess.run(['curl','-fsSL','--retry','3',u,'-o',str(p)],check=True)
 h=hashlib.sha256(p.read_bytes()).hexdigest(); assert h==x['sha256'],n
 return dict(local=str(p),path=x['repository_path'],sha256=h,bytes=p.stat().st_size,commit=commit)
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex: a=list(ex.map(fetch,required))
Path('source-hashes.json').write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n');print('verified',len(a))
