"""Confirm that a fresh reconstruction matches the live measurement."""
from pathlib import Path
import csv,sys,hashlib

if not __debug__:raise RuntimeError('enable assertions')
reference=Path(__file__).resolve().parents[1]/'evidence/drape45/live.csv'
trial=Path(sys.argv[1])
def read(f):
    with f.open() as stream:return list(csv.DictReader(stream))
a,b=read(reference),read(trial)
assert len(a)==len(b)==2304
peak={k:0 for k in ('yaw','fit','root_mm','max_deg')}
for old,new in zip(a,b):
    assert old.keys()==new.keys()
    for k in old:
        if k in peak:
            gap=abs(float(old[k])-float(new[k]))
            assert gap<=1.e-5,(old['video_frame'],k,gap)
            peak[k]=max(peak[k],gap)
        else:
            assert old[k]==new[k],(old['video_frame'],k)
print('PASS 2304 surface digests, counts and frame IDs. Peak numeric differences',peak)
for file in (reference,trial):print(file.name,hashlib.sha256(file.read_bytes()).hexdigest())
