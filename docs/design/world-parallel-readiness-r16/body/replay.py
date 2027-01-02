from run import *
import sys
n=int(sys.argv[1]);case=sys.argv[2];p=OUT16/f'R16-{case}-{n}.json';orig=json.loads(p.read_text());v=route16(n,case)
raw=(json.dumps(v,indent=2,default=lambda x:x.item())+'\n').encode()
h=hashlib.sha256(raw).hexdigest();h0=hashlib.sha256(p.read_bytes()).hexdigest()
# Earlier failed branches predate fallback instrumentation. Compare full physical history after dropping only newly introduced false marker.
norm=lambda x:json.loads(json.dumps(x,default=lambda y:y.item()))
a=norm(v);b=norm(orig)
for r in (a,b):
 for ph in r['phases']:
  for row in ph['history']:
   if row.get('fallback_min_relative_force') is False:row.pop('fallback_min_relative_force')
res=dict(case=case,n=n,expected_sha256=h0,replayed_sha256=h,byte_match=h==h0,physical_record_match=a==b,only_false_marker_ignored=(h!=h0 and a==b))
(OUT16/f'REPLAY-{case}-{n}.json').write_text(json.dumps(res,indent=2)+'\n');print(res,flush=True)
