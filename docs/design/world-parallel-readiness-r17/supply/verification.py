from topology import *
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import shortest_path
# Independently enumerate equal-level components with ndimage and all-pairs shortest paths.
def independent(z,conn):
 N=z.size;f=z.ravel();labels=np.full(N,-1,int);poss=[set() for _ in range(N)];roots=[]
 s=np.ones((3,3),int) if conn==8 else np.array([[0,1,0],[1,1,1],[0,1,0]])
 for h in np.unique(z):
  a,n=label(z==h,s);groups=[np.flatnonzero(a.ravel()==i) for i in range(1,n+1)];groups.sort(key=lambda g:g[0])
  for cells in groups:
   mp={int(i):k for k,i in enumerate(cells)};ij=[];seeds={}
   for i in cells:
    for j in neighbors(int(i),z.shape,conn):
     if j in mp:ij.append((mp[int(i)],mp[j]))
     elif f[j]<h:
      for k in poss[j]:seeds.setdefault(k,set()).add(mp[int(i)])
   if not seeds:
    roots.append(int(cells[0]));k=len(roots)-1
    for i in cells:poss[i]={k};labels[i]=k
    continue
   if ij:
    ii,jj=np.array(ij).T;g=csr_matrix((np.ones(len(ii)),(ii,jj)),shape=(len(cells),len(cells)))
   else:g=csr_matrix((len(cells),len(cells)))
   d=shortest_path(g,directed=False,unweighted=True)
   keys=sorted(seeds);dist=np.array([d[list(seeds[k])].min(axis=0) for k in keys]).T
   for i,row in zip(cells,dist):
    p={k for k,v in zip(keys,row) if v==row.min()};poss[i]=p;labels[i]=min(p)
 return labels.reshape(z.shape),roots,np.array([len(x)>1 for x in poss]).reshape(z.shape)
rng=np.random.default_rng(713);cases={**fixtures(),**{f'random_{i:02d}':rng.integers(0,5,size=(8,9)).astype(float) for i in range(24)}}
rows=[]
for name,z in cases.items():
 for conn in (4,8):
  a,r,amb,ev=plateau_route(z,conn);b,s,amb2=independent(z,conn)
  assert r==s and np.array_equal(a,b) and np.array_equal(amb,amb2),(name,conn,r,s)
  tree=merge_tree(z,conn);st=np.ones((3,3),int) if conn==8 else np.array([[0,1,0],[1,1,1],[0,1,0]])
  err=0
  for e in tree:
   l,n=label(z<=e['level'],st);err+=int(n!=e['components'] or sorted(int((l==i).sum()) for i in range(1,n+1))!=e['component_sizes'])
  assert err==0
  rows.append(dict(case=name,connectivity=f'D{conn}',cells=z.size,roots=len(r),label_mismatch=int((a!=b).sum()),ambiguous_mask_mismatch=int((amb!=amb2).sum()),merge_levels=len(tree),merge_disagreement=err,actual_qualified=False))
write('INDEPENDENT-PLATEAU-CHECKS.tsv',rows)
# Near-flat perturbations produce different topology; no undocumented tolerance merges them.
z=fixtures()['single_outlet'];cases=[]
for eps in (0,1e-7,1e-4):
 a=z.copy();a[0,0]-=eps
 l,r,m,e=plateau_route(a,4)
 cases.append(dict(perturbation_m=eps,basin_count=len(r),root_ids=r,actual_measurement_resolution_known=False,qualified=False))
dump('NEAR-FLAT-NEGATIVE.json',cases)
