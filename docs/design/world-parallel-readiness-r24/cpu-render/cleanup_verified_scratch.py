#!/usr/bin/env python3
"""Delete only prior ephemeral replay files proven byte-identical to existing durable originals."""
import pathlib,hashlib,json
ROOT=pathlib.Path(__file__).resolve().parents[2];out=ROOT/'parallel-r24/cpu-render/results/verified-scratch-cleanup.json'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()
records=[];skipped=[]
for n in range(9,24):
 old=pathlib.Path(f'/tmp/r{n}-e2-native');base=ROOT/f'parallel-r{n}'
 if not old.is_dir() or not base.is_dir():continue
 candidates={}
 for d in (base/'contract/evidence',base/'contract/build',base/'cpu-render'):
  if not d.is_dir():continue
  for p in d.rglob('*'):
   if p.is_file() and not p.is_symlink():
    try:candidates.setdefault((p.name,p.stat().st_size),[]).append(p)
    except FileNotFoundError:pass
 for p in sorted(old.rglob('*')):
  if not p.is_file() or p.is_symlink():continue
  size=p.stat().st_size
  if size==0:continue
  refs=candidates.get((p.name,size),[])
  # generated executable 'native' may have a different basename from native durable build
  if p.name=='native':refs=refs+[f for f in (base/'contract/build').glob('*')if f.is_file()and f.stat().st_size==size]
  if not refs:continue
  h=sha(p);ref=next((a for a in refs if sha(a)==h),None)
  if ref is not None:
   records.append({'scratch':str(p),'durable':str(ref.relative_to(ROOT)),'bytes':size,'sha256':h})
   p.unlink()
summ={'scope':'exact byte-identical duplicate scratch files only; previous durable source untouched, unique files untouched','count':len(records),'bytes':sum(x['bytes']for x in records),'records':records}
out.write_text(json.dumps(summ,indent=2)+'\n');print(summ['count'],summ['bytes'])
