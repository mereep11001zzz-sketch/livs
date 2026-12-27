import csv,gzip,json,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent;W=P.parent
def locate(stage,file):
 p=W/stage/file
 if p.exists():return p
 return next(W.parent.glob('*/'+stage+'/'+file))
life=locate('w131-life','fixture.json');ledger=locate('w139-district','ledger.csv.gz') if (W/'w139-district/ledger.csv.gz').exists() else None
if ledger is None:
 parts=sorted(next(W.parent.glob('*/w139-district/split-manifest.json')).parent.glob('ledger.csv.gz.part*'))
 assert parts
 raw=b''.join(p.read_bytes() for p in parts)
 import io
 stream=gzip.open(io.BytesIO(raw),'rt')
else:
 raw=ledger.read_bytes();stream=gzip.open(ledger,'rt')
assert hashlib.sha256(raw).hexdigest()=='39cda436b96035b5d6275026094e224cb93892a00d044f9171810c01334ac4d0', 'wrong W139 ledger (must be corrected frozen source)'
assert hashlib.sha256(life.read_bytes()).hexdigest()=='9725c81261bdf22907883a3080f9b1218674a298b86a13ee2d2b62415b58530c', 'wrong W131 fixture'
with stream as fp:r=next(x for x in csv.DictReader(fp) if x['scenario']=='DEFICIT_BUNDLE' and x['action']=='daily-grocery-release' and x['day']=='0' and x['unit']=='protein_chilled_g')
f=json.load(open(life));actor=[p['id'] for p in f['people']];chair=next(k for k in f['asset_links'] if k.startswith('object:'));lot,q=r['lot_ids'].split('=')
assert len(actor)==8 and q==r['quantity']=='520'
# Stable original IDs retained, ownership/grants are hypothetical transaction fixture, not recovered actual rights.
seed={'world_id':f['world_id'],'branch_id':f['branch_id'],'actors':actor,'assets':{chair:{'owner':'liv:w131-aya','grants':['liv:w131-mio','liv:w131-ren']}},'lots':{lot:{'unit':'protein_chilled_g','expires_min':4320,'initial_quantity':int(q),'holdings':{'liv:w131-sora':int(q)},'grants':{'liv:w131-sora':['liv:w131-aya','liv:w131-ren']},'consumed':0,'disposed':0}},'reservations':{}}
out={'scope':'IDs and quantity extracted; ownership and grants are synthetic hypotheses, expiry 3 world days from W139 fixture not real safety','source_sha256':{'W131 fixture':hashlib.sha256(life.read_bytes()).hexdigest(),'corrected W139 fixed ledger':hashlib.sha256(raw).hexdigest()},'source_row':r,'seed':seed}
(P/'fixture.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
