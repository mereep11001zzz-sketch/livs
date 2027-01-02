from pathlib import Path
import csv,json,sys,math
P=Path(sys.argv[1]);rows=list(csv.DictReader((P/'contact-probes.csv').open()))
bad=[];maxerr=dict(force=0,compression=0,closure=0,dissipation_rate=0)
for k,v in enumerate(rows):
 a={n:float(s)for n,s in v.items()};d=.72+a['compression_target']-.72;c=a['hand_speed']-a['point_speed'];cap=a['cap']
 active=cap>0 and 0<d and a['compression_target']<=.025 and abs(a['z'])<=.02
 # Independently calculate unilateral/cap projection via min of positive quantities.
 spring=min(cap,max(0,10000*d))if active else 0
 F=min(cap,max(0,10000*d+240*c))if active else 0
 exp=dict(force=F,compression=d if active else 0.,closure=c,dissipation_rate=max(0,(F-spring)*c)if active else 0)
 for n,x in exp.items():
  e=abs(a[n]-x);maxerr[n]=max(maxerr[n],e)
  if e>1e-9:bad.append([k,n,x,a[n]])
 if (a['force']<0 or a['force']>cap or a['dissipation_rate']<0):bad.append([k,'unilateral_capacity_dissipation'])
r=dict(scope='isolated force law, no impact event or coupled-body safety proof',cases=len(rows),checks=len(rows)*5,failed=len(bad),max_error=maxerr,failures=bad)
(P/'CONTACT-LAW-AUDIT.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
assert not bad
