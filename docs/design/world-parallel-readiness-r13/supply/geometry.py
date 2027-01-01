from pathlib import Path
import csv,json,math,hashlib,os
import numpy as np
D=Path(__file__).resolve().parent;R=D.parents[1];P12=R/'parallel-r12/supply'
if os.environ.get('R13_OUTPUT'):D=Path(os.environ['R13_OUTPUT']);D.mkdir(exist_ok=True,parents=True)
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def J(p):return json.loads(p.read_text())
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def write(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
lock=[]
for n in ('source-lock.json','subcell-geometry.tsv','face-crests.tsv','route-monthly.tsv','R11-R12-COMPARISON.json','GEOMETRY-AUDIT.json','GEOMETRY-REFINEMENT.json','CLOSED-COMPONENT-CHECKS.tsv','SOURCE-TO-SUPPLY.json','GEOMETRY-CONTROLS.json','HYDRAULIC-CONTROLS.json'):
 p=P12/n;assert H(p)==next(x['sha256'] for x in J(P12/'TRACK-MANIFEST.json')['files'] if x['path']==n);lock.append(dict(path=str(p.relative_to(R)),sha256=H(p),bytes=p.stat().st_size))
for x in J(P12/'source-lock.json'):
 p=R/x['path'];assert H(p)==x['sha256'];lock.append(x)
src=(P12/'geometry.py').read_text();exec(src[src.index('def tri('):src.index('controls=[]')])
cells=T(P12/'subcell-geometry.tsv');groups=list(dict.fromkeys(x['group'] for x in cells));faces=T(P12/'face-crests.tsv')
audit=[];curve_rows=[];profile_rows=[]
for g in groups:
 nd=sorted([x for x in cells if x['group']==g],key=lambda x:int(x['index']));n=len(nd)
 raw=(P12/f'{g}-D4-mid.tsv').read_text().splitlines();nn,_,_=raw[0].split();assert n==int(nn)
 face=[x for x in faces if x['group']==g]
 curve=[];max4=max16=0.;sum4=sum16=0.;samples=0
 for i,x in enumerate(nd):
  p=[float(x[k]) for k in ('center_z_m','NW_m','NE_m','SE_m','SW_m')];A=float(x['area_m2']);levels=sorted(set(p))
  hs=sorted(set([*levels,*[a+(b-a)*q/16 for a,b in zip(levels,levels[1:]) for q in range(1,16)]]))
  vv=[cell_va(h,p,A)[0] for h in hs];assert all(vv[j+1]>vv[j] for j in range(len(vv)-1))
  orig=[float(t) for t in raw[1+i].split()];assert orig[0]==p[0] and orig[1]==A
  t=[*orig[:5],len(hs),*[v for h,V in zip(hs,vv) for v in (h,V)],*orig[-12:]]
  curve.append(' '.join(f'{v:.17g}' for v in t))
  curve_rows.append(dict(group=g,index=i,cell_id=x['cell_id'],raw_center_m=p[0],minimum_m=min(p),maximum_m=max(p),points_16=len(hs),volume_at_top_m3=vv[-1],actual_qualified=False))
  if len(levels)>1:
   for q in (.03,.13,.37,.71):
    h=levels[0]+q*(levels[-1]-levels[0]);k=min(len(levels)-2,int(np.searchsorted(levels,h,side='right')-1));lo,hi=levels[k:k+2]
    true=cell_va(h,p,A)[0]
    errs=[]
    for ns in (4,16):
     d=(hi-lo)/ns;j=min(ns-1,int((h-lo)/d));ha=lo+j*d;hb=ha+d;va=cell_va(ha,p,A)[0];vb=cell_va(hb,p,A)[0]
     errs.append(abs(va+(h-ha)/d*(vb-va)-true)/max(1,A*(levels[-1]-levels[0])))
    max4=max(max4,errs[0]);max16=max(max16,errs[1]);sum4+=errs[0];sum16+=errs[1];samples+=1
 # Use same R12 4-section file for regression without rebuilding it.
 p=P12/f'{g}-D4-mid.tsv';expected=next(x['sha256'] for x in J(P12/'TRACK-MANIFEST.json')['files'] if x['path']==p.name);assert H(p)==expected;lock.append(dict(path=str(p.relative_to(R)),sha256=H(p),bytes=p.stat().st_size))
 for conn,mode in [(4,'mid'),(8,'mid'),(4,'profile')]:
  sub=[x for x in face if conn==8 or x['diagonal']=='0'];ip=D/f'{g}-D{conn}-{mode}-curve16.tsv'
  with ip.open('w') as f:
   f.write(f'{n} {len(sub)*(2 if mode=="profile" else 1)} 10\n')
   for row in curve:f.write(row+'\n')
   for e in sub:
    mid=float(e['candidate_face_mid_m']);lo=float(e['candidate_face_low_m']);hi=float(e['candidate_face_high_m']);width=10/math.sqrt(2) if e['diagonal']=='1' else 10.
    ce=[(mid,width)] if mode!='profile' else [(mid-(hi-lo)/(2*math.sqrt(3)),width/2),(mid+(hi-lo)/(2*math.sqrt(3)),width/2)]
    for h,w in ce:
     f.write(' '.join(f'{v:.17g}' for v in [int(e['a']),int(e['b']),h,w,int(e['diagonal']),int(e['prior_block_direction'])])+'\n')
    if mode=='profile':profile_rows.append(dict(group=g,a=e['a'],b=e['b'],face_low_m=lo,face_high_m=hi,gauss_1_m=ce[0][0],gauss_2_m=ce[1][0],sum_candidate_width_m=sum(w for h,w in ce),actual_width_qualified=False))
 audit.append(dict(group=g,fine_cells=n,geometry_samples=samples,max_scaled_error4=max4,max_scaled_error16=max16,mean_scaled_error4=sum4/max(1,samples),mean_scaled_error16=sum16/max(1,samples),actual_qualified=False))
# Independently used prior per-cell states are also locked to the archived R12 manifest.
for g in groups:
 for conn in ('D4','D8'):
  n=f'{g}-{conn}-mid-ns8-init0-cells.tsv';p=P12/n;assert H(p)==next(x['sha256'] for x in J(P12/'TRACK-MANIFEST.json')['files'] if x['path']==n);lock.append(dict(path=str(p.relative_to(R)),sha256=H(p),bytes=p.stat().st_size))
write('curve16-index.tsv',curve_rows);write('profile-quadrature.tsv',profile_rows);dump('GEOMETRY-REFINE.json',audit);dump('source-lock.json',lock)
