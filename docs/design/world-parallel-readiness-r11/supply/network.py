from pathlib import Path
import csv,json,math,hashlib,os
import numpy as np,networkx as nx
D=Path(__file__).resolve().parent;R=D.parents[1];P10=R/'parallel-r10/supply';P9=R/'parallel-r09/supply';P7=R/'parallel-r07/supply';P=R/'parallel-r03/supply'
if os.environ.get('R11_OUTPUT'):D=Path(os.environ['R11_OUTPUT']);D.mkdir(exist_ok=True,parents=True)
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def J(p):return json.loads(p.read_text())
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def write(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
lock=[]
for n in ('source-lock.json','cell-spill.tsv','plateau-storage.tsv','FLOOD-SUMMARY.json','R09-BLOCKED-EDGE-DIAGNOSIS.tsv','route-monthly.tsv','R09-R10-COMPARISON.json','SCENARIO-COMPARISON.json','SOURCE-TO-SUPPLY.json','N03-CAPACITY-SENSITIVITY.json'):
 p=P10/n;assert H(p)==next(x['sha256'] for x in J(P10/'TRACK-MANIFEST.json')['files'] if x['path']==n);lock.append(dict(path=str(p.relative_to(R)),sha256=H(p),bytes=p.stat().st_size))
for x in J(P10/'source-lock.json'):
 p=R/x['path'];assert H(p)==x['sha256'];lock.append(x)
dump('source-lock.json',lock)
source=np.load(P/'sources/N08-geography-design-r02.npz');z=source['z'].ravel();land=source['land'].ravel();W=3000;Hh=1500;area=4*math.pi*1250000**2/(W*Hh)
cell=T(P10/'cell-spill.tsv');block=T(P9/'terrain-edges.tsv');runoff=T(P9/'cell-runoff.tsv');old=T(P10/'route-monthly.tsv')
groups=list(dict.fromkeys(x['group'] for x in cell));audit=[];edgesall=[];nodesall=[]
for name in groups:
 rows=sorted([x for x in cell if x['group']==name],key=lambda x:int(x['cell_id']));ids=[int(x['cell_id']) for x in rows];lookup={k:i for i,k in enumerate(ids)}
 assert all(z[k]==int(x['raw_z_m']) and land[k] for k,x in zip(ids,rows))
 seed=[x['seed']=='True' for x in rows];filled=[float(x['fill_depth_m']) for x in rows];plate=[int(x['plateau_id']) for x in rows];orig={(int(x['cell_id']),int(x['downstream_id'])) for x in block if x['group']==name and x['classification']!='positive_grade_candidate'}
 monthly=np.zeros((len(rows),12))
 for m in range(1,13):
  vals={int(x['coarse_id']):float(x['runoff_mm']) for x in runoff if x['group']==name and int(x['month'])==m}
  monthly[:,m-1]=[vals[(k//W//10)*300+k%W//10]*area/1000 for k in ids]
 src=np.array([float(x['input_m3']) for x in sorted([x for x in old if x['group']==name and x['mode']=='bounded_geometry' and int(x['year'])==2],key=lambda x:int(x['month']))])
 diff=float(abs(monthly.sum(axis=0)-src).max())/max(1,float(src.sum()));assert diff<1e-12
 es=[]
 for a,k in enumerate(ids):
  ri,ci=divmod(k,W)
  for dr in (-1,0,1):
   for dc in (-1,0,1):
    if not(dr or dc) or not 0<=ri+dr<Hh:continue
    q=(ri+dr)*W+(ci+dc)%W;b=lookup.get(q,-1)
    if b<=a:continue
    diagonal=int(bool(dr and dc));crest=max(int(z[k]),int(z[q]))
    flag=1 if (k,q) in orig else (-1 if (q,k) in orig else 0)
    es.append(dict(group=name,a=a,b=b,cell_a=k,cell_b=q,raw_z_a_m=int(z[k]),raw_z_b_m=int(z[q]),candidate_crest_m=crest,diagonal=diagonal,prior_block_direction=flag,cross_R10_plateau=plate[a]!=plate[b],actual_qualified=False))
 es.sort(key=lambda x:(x['a'],x['b']));edgesall.extend(es)
 assert len({(x['a'],x['b']) for x in es})==len(es)
 stats=[]
 for allow in (0,1):
  subset=[x for x in es if allow or not x['diagonal']];G=nx.Graph();G.add_nodes_from(range(len(rows)));G.add_edges_from((x['a'],x['b']) for x in subset)
  closed=[c for c in nx.connected_components(G) if not any(seed[i] for i in c)]
  closed_count=sum(len(c) for c in closed)
  # All unresolved closed cells get storage (no fake outlet via diagonal or boundary).
  stats.append(dict(connectivity='D8' if allow else 'D4',edges=len(subset),closed_components=len(closed),closed_cells=closed_count,closed_candidate_annual_input_m3=float(sum(monthly[list(c)].sum() for c in closed)),prior_block_edges=sum(x['prior_block_direction']!=0 for x in subset)))
  for width in ((10.,30.) if not allow else (10.,)):
   ip=D/f'{name}-D{8 if allow else 4}-w{int(width)}.tsv'
   with ip.open('w') as f:
    f.write(f'{len(rows)} {len(subset)} {width:.17g}\n')
    for a,k in enumerate(ids):f.write(' '.join(f'{v:.17g}' for v in [float(z[k]),area,int(seed[a]),filled[a],plate[a],*monthly[a]])+'\n')
    for e in subset:
     w0=width/math.sqrt(2) if e['diagonal'] else width
     f.write(' '.join(f'{v:.17g}' for v in [e['a'],e['b'],e['candidate_crest_m'],w0,e['diagonal'],e['prior_block_direction']])+'\n')
 for a,k in enumerate(ids):nodesall.append(dict(group=name,index=a,cell_id=k,z_m=int(z[k]),area_m2=area,R10_spill_level_m=int(z[k]+filled[a]),R10_plateau=plate[a],designated_seed=seed[a],physical_storage_area_reused=False,actual_qualified=False))
 audit.append(dict(group=name,fine_cells=len(rows),physical_area_m2=len(rows)*area,open_seeds=sum(seed),R10_monthly_input_match_relative=diff,initial_filled_hypothesis_m3=sum(x*area for x in filled),connectivity=stats,actual_qualified=False))
write('wet-grid-cells.tsv',nodesall);write('wet-grid-edges.tsv',edgesall);dump('NETWORK-AUDIT.json',audit)
