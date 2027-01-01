"""Conservative candidate bridge: spherical Voronoi mesh → R01 150×300 equal-area grid.
Sampled overlaps then positive balancing; NOT exact spherical polygon clipping,
not accepted climate forcing. Independent analytic scalar tests, no coefficient fitting."""
import sys,pathlib,json,hashlib,time
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.optimize import linprog
P=pathlib.Path(__file__).parent
sys.path.insert(0,str(P.parent/'climate'))
from run import geometry
R=1250000.;H=150;W=300;N=H*W
# Target centers and quadrature in z and longitude, exactly equal-area parameterization.
def points(q):
 z=1-2*(np.arange(H)[:,None]+(np.arange(q)+.5)/q)/H
 lam=(np.arange(W)[:,None]+(np.arange(q)+.5)/q)*2*np.pi/W-np.pi
 Z=z[:,None,:,None]+np.zeros((1,W,1,q));L=lam[None,:,None,:]+np.zeros((H,1,q,1))
 d=np.sqrt(np.maximum(0,1-Z*Z));return np.stack([d*np.cos(L),d*np.sin(L),Z],axis=-1).reshape(N,q*q,3)
def integral_test(mesh,lev,q):
 # Areas normalized such that whole sphere total target cells = N.
 t=points(q);p=mesh['p'];A=mesh['A']/(4*np.pi*R**2/N);tree=cKDTree(p)
 idx=tree.query(t.reshape(-1,3),workers=1)[1].reshape(N,q*q)
 rr=np.repeat(np.arange(N),q*q);cc=idx.ravel()
 # row-stochastic quadrature overlaps; possible slight column residual.
 M=coo_matrix((np.ones(len(rr))/(q*q),(rr,cc)),shape=(N,len(p))).tocsr()
 row_count=np.diff(M.indptr);unique=(row_count==1);origcol=np.asarray(M.sum(0)).ravel()
 raw_col_max=float(np.max(abs(origcol-A)/A));raw_total=float(abs(origcol.sum()-A.sum())/N)
 # Allocate only boundary target cells. Interior cells keep weight 1; exact source
 # area residual is solved over sampled positive adjacency. Nonnegative constrained
 # linear program minimizes abs changes to actual sampled overlap; infeasible is a failure, never silently expanded.
 hit=M[~unique].tocoo();fixed=np.asarray(M[unique].sum(0)).ravel();need=A-fixed
 if need.min()<-1e-10:return {'level':lev,'quadrature':q,'status':'INFEASIBLE_INTERIOR','raw_col_max':raw_col_max,'negative_source_remaining':float(need.min())}
 nvar=len(hit.data);nr=(~unique).sum()
 # x weights, t auxiliary absolute deviation. A_eq includes each boundary row and source col.
 from scipy.sparse import hstack, vstack, eye
 j=np.arange(nvar);Aeq=coo_matrix((np.ones(2*nvar),(np.r_[hit.row,nr+hit.col],np.r_[j,j])),shape=(nr+len(p),nvar)).tocsr()
 Ae=hstack([Aeq,coo_matrix((nr+len(p),nvar))],format='csr')
 I=eye(nvar,format='csr');U=vstack([hstack([I,-I]),hstack([-I,-I])],format='csr')
 eq=np.r_[np.ones(nr),need];ub=np.r_[hit.data,-hit.data];obj=np.r_[np.zeros(nvar),np.ones(nvar)]
 sol=linprog(obj,A_ub=U,b_ub=ub,A_eq=Ae,b_eq=eq,bounds=(0,None),method='highs')
 if not sol.success:return {'level':lev,'quadrature':q,'status':'INFEASIBLE_BALANCE','raw_col_max':raw_col_max,'solver_status':sol.status,'solver_message':sol.message}
 rfull=np.flatnonzero(~unique)[hit.row];fix=M[unique].tocoo();fr=np.flatnonzero(unique)[fix.row]
 Q=coo_matrix((np.r_[sol.x[:nvar],fix.data],(np.r_[rfull,fr],np.r_[hit.col,fix.col])),shape=M.shape).tocsr()
 col=np.asarray(Q.sum(0)).ravel();row=np.asarray(Q.sum(1)).ravel()
 # analytic smooth scalar cell center approximation and high-order target sample mean, plus an intentionally
 # discontinuous seam/pole feature. This is a bounded candidate scalar test, not atmosphere or exact overlap.
 quad=points(8);x,y,z=p.T
 f=1+.25*x-.17*y+.15*z+.21*x*y
 exact=np.mean(1+.25*quad[:,:,0]-.17*quad[:,:,1]+.15*quad[:,:,2]+.21*quad[:,:,0]*quad[:,:,1],axis=1)
 f2=np.where((p@np.array([-0.97,.08,.2]))>.91,3.,.4)
 methods={}
 for name,m in [('sampled_unbalanced',M),('positive_balanced',Q)]:
  d=m@f;d2=m@f2;u=m@np.ones(len(p))
  methods[name]={'uniform_linf':float(np.max(abs(u-1))), 'source_sum_error_smooth':float(abs(d.sum()-A@f)/abs(A@f)), 'source_sum_error_discontinuous':float(abs(d2.sum()-A@f2)/abs(A@f2)), 'analytic_target_l2':float(np.linalg.norm(d-exact)/np.linalg.norm(exact-1)), 'minimum_discontinuous':float(d2.min()), 'maximum_discontinuous':float(d2.max())}
 # actual overlap weights stored for this candidate, sparse arrays and source mesh directions.
 path=P/f'remap-level{lev}-q{q}.npz';np.savez_compressed(path,indices=Q.indices,indptr=Q.indptr,weights=Q.data,shape=Q.shape,source_centers=p,source_area_m2=mesh['A'],target_area_m2=4*np.pi*R**2/N)
 return dict(level=lev,quadrature=q,status='BOUNDED_BALANCED_CANDIDATE',source_cells=len(p),target_cells=N,raw_col_max=raw_col_max,raw_total_relative=raw_total,
              absolute_adjustment_fraction=float(np.sum(abs(sol.x[:nvar]-hit.data))/N),boundary_cells=int(nr),matrix_nnz=int(Q.nnz),
              column_area_rel_max=float(np.max(abs(col-A)/A)),row_area_abs_max=float(np.max(abs(row-1))),min_weight=float(Q.data.min()),methods=methods,weights_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
def main():
 results=[]
 for lev in [2,3,4]:
  m=geometry(lev,R)
  r=integral_test(m,lev,4);results.append(r);print(lev,r['status'],r.get('raw_col_max'),r.get('column_area_rel_max'),r.get('methods',{}).get('positive_balanced',{}),flush=True)
 # Predeclared tests: transfer closure only; no climate field qualification.
 checks=[]
 for r in results:
  ok=r['status']=='BOUNDED_BALANCED_CANDIDATE'
  checks.append(dict(level=r['level'],name='bounded_positive_overlap',passed=ok))
  if not ok:continue
  d=r['methods']['positive_balanced']
  for k,v in [('global_source_area_relative',r['column_area_rel_max']<1e-9),('target_cell_area_normalized',r['row_area_abs_max']<1e-10),('constant_field',d['uniform_linf']<1e-10),('smooth_extensive',d['source_sum_error_smooth']<1e-10),('discontinuous_extensive',d['source_sum_error_discontinuous']<1e-10),('boundedness',r['min_weight']>=-1e-12 and d['minimum_discontinuous']>=.4-1e-10 and d['maximum_discontinuous']<=3+1e-10)]:
   checks.append(dict(level=r['level'],name=k,passed=bool(v)))
 out=dict(status='CANDIDATE_DIAGNOSTIC_REMAP_ONLY',target={'H':H,'W':W,'area':'4*pi*R^2/(H*W)','orientation':'z north-to-south, lon -pi to pi','radius_m':R},source='Q01 spherical Voronoi analytic mesh; not actual atmospheric flux output',results=results,checks=checks,passed=sum(x['passed'] for x in checks),failed=sum(not x['passed'] for x in checks),qualified_global=False,allow_as_supply=False)
 (P/'REMAP-RESULTS.json').write_text(json.dumps(out,indent=2)+'\n');print('remap tests',out['passed'],out['failed'])
if __name__=='__main__':main()
