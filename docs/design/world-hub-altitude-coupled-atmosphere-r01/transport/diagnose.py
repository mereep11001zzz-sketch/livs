"""K4 route structural lower bound and endpoint grade bottleneck diagnostics."""
import pathlib,sys,json,numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
p=pathlib.Path(sys.argv[1]);b=pathlib.Path(sys.argv[2]);k4=pathlib.Path(sys.argv[3]);z=np.fromfile(k4,'<i2');L=np.fromfile(b/'terrain-base/D-land.bin','u1').astype(bool);T=np.load(pathlib.Path('w119-transport/inputs/territorial-allocation-candidate.npz'))['territorial_index_candidate'].ravel()
def km(x,y):
 x=np.asarray(x);y=np.asarray(y);r,c=np.divmod(x,3000);rr,cc=np.divmod(y,3000);lat=np.arcsin(1-2*(r+.5)/1500);lt=np.arcsin(1-2*(rr+.5)/1500)
 return 2500*np.arcsin(np.clip(np.sqrt(np.sin((lt-lat)/2)**2+np.cos(lat)*np.cos(lt)*np.sin((cc-c)*np.pi/3000)**2),0,1))
def minimax(path,limit):
 path=np.array(path);g=z[path].astype(float);n=len(g);cap=km(path[:-1],path[1:])*10*limit
 row=[];col=[];data=[];bb=[]
 def add(c,d,b):
  r=len(bb);row.extend([r]*len(c));col.extend(c);data.extend(d);bb.append(b)
 for i,c in enumerate(cap):
  add([i,i+1],[1,-1],c);add([i,i+1],[-1,1],c)
 for i,gi in enumerate(g):
  add([i,n],[1,-1],gi);add([i,n],[-1,-1],-gi)
 bo=[(None,None)]*n+[(0,None)];bo[0]=(g[0],g[0]);bo[n-1]=(g[-1],g[-1])
 res=linprog(np.r_[np.zeros(n),1],A_ub=coo_matrix((data,(row,col)),shape=(len(bb),n+1)).tocsr(),b_ub=bb,bounds=bo,method='highs')
 if not res.success:return None
 hh=res.x[:n];off=hh-g;v=abs(np.diff(hh))/(10*km(path[:-1],path[1:]))
 assert v.max(initial=0)<=limit+1e-7 and abs(hh[0]-g[0])<1e-7 and abs(hh[-1]-g[-1])<1e-7
 return {'mathematical_min_possible_max_abs_offset_m':float(res.x[-1]),'profile_max_positive_offset_m':float(max(off.max(initial=0),0)),'profile_max_negative_offset_m':float(max((-off).max(initial=0),0)),'profile_grade_max_pct':float(v.max(initial=0))}
rows=[]
for r in json.load(open(p/'pilots.json')):
 old=r['original_path_cells'];allowed=set(T[old]);a={'route_id':r['route_id'],'endpoint_local_exits':[],'profile_minimax':{}}
 for name,c in [('from',old[0]),('to',old[-1])]:
  y,x=divmod(c,3000)
  nei=[yy*3000+xx%3000 for yy,xx in [(y-1,x),(y+1,x),(y,x-1),(y,x+1)] if 0<=yy<1500]
  rr=[]
  for i in nei:
   if L[i]:
    grade=float(abs(int(z[i])-int(z[c]))/(10*km(c,i)))
    rr.append({'neighbor_cell':i,'neighbor_height_m':int(z[i]),'grade_pct':grade,'prior_route_owner_allowed':bool(T[i] in allowed)})
  a['endpoint_local_exits'].append({'endpoint':name,'cell_id':c,'height_m':int(z[c]),'land_neighbors':rr,'allowed_grade6_neighbors':sum(n['grade_pct']<=6 and n['prior_route_owner_allowed'] for n in rr),'allowed_grade12_neighbors':sum(n['grade_pct']<=12 and n['prior_route_owner_allowed'] for n in rr)})
 k=r['comparisons']['H'];candidates={'fixed':old}
 for key,x in k['reroutes'].items():
  if x and key.startswith('None'):candidates['mixed_'+key]=x['path_cells']
 for key,path in candidates.items():a['profile_minimax'][key]={str(th):minimax(path,th) for th in [6,12]}
 rows.append(a)
(p/'endpoint-structural-limits.json').write_text(json.dumps({'scope':'Coarse four-neighbor endpoint diagnostics and LP lower bound for maximum vertical profile offset; fixed horizontal path, grade and endpoint elevations only, no engineering design feasibility. Not an impossibility proof for wider/finer roads.', 'rows':rows},indent=2))
for a in rows:
 print(a['route_id'],[(x['endpoint'],x['allowed_grade6_neighbors'],x['allowed_grade12_neighbors']) for x in a['endpoint_local_exits']],{k:{t:(round(v['mathematical_min_possible_max_abs_offset_m'],1) if v else None) for t,v in w.items()} for k,w in a['profile_minimax'].items()})
