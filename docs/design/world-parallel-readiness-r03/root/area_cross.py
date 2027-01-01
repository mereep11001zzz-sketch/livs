"""Independent audit of R03 geometric overlap arrays against frozen R02 numerical bridge."""
from pathlib import Path
import json,hashlib,numpy as np
from scipy.sparse import csr_matrix
P=Path(__file__).resolve().parent;R=P.parents[1]/'parallel-r02';C=P.parent/'climate'
def load(f):
 with np.load(f) as d:
  return csr_matrix((d['weights'],d['indices'],d['indptr']),shape=tuple(d['shape'])),d['source_centers'],d['source_area_m2'],float(d['target_area_m2'])
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
rows=[];tests=[]
def ck(k,v):tests.append({'name':k,'pass':bool(v)});assert v,k
for level,oldq in [(2,4),(3,4),(4,8)]:
 op=R/'root'/f'remap-level{level}-q{oldq}.npz';npth=C/f'area-lev{level}-q16.npz'
 old,c,a,t=load(op);new,d,b,u=load(npth)
 ck('same centers '+str(level),np.array_equal(c,d));ck('same source areas '+str(level),np.array_equal(a,b));ck('same target area '+str(level),abs(t-u)/u<1e-12)
 ck('same shape '+str(level),old.shape==new.shape)
 ck('new positive '+str(level),np.min(new.data)>0)
 ck('rows normalized '+str(level),np.max(abs(np.asarray(new.sum(1)).ravel()-1))<1e-10)
 ck('source area preserved '+str(level),np.max(abs(np.asarray(new.sum(0)).ravel()*u-b)/b)<1e-9)
 D=new-old
 tv=np.asarray(abs(D).sum(1)).ravel()/2
 nzold=old.copy();nzold.data[:]=1
 nznew=new.copy();nznew.data[:]=1
 overlap=nzold.multiply(nznew)
 # Not independent observed terrain or field. Numerically compare real weights, not only global totals.
 vals=[1+c[:,0]*.25-c[:,1]*.17+c[:,2]*.15+c[:,0]*c[:,1]*.21,np.where(c@np.array([-.97,.08,.2])>.91,3.,.4)]
 differences=[float(np.linalg.norm(D@v)/np.linalg.norm(new@v)) for v in vals]
 rows.append(dict(level=level,source_cells=len(c),target_cells=new.shape[0],old_nnz=old.nnz,new_nnz=new.nnz,shared_nnz=overlap.nnz,new_only_nnz=new.nnz-overlap.nnz,old_only_nnz=old.nnz-overlap.nnz,mean_target_total_variation=float(tv.mean()),max_target_total_variation=float(tv.max()),p95_target_total_variation=float(np.quantile(tv,.95)),field_l2_difference=differences,old_sha256=sha(op),new_sha256=sha(npth)))
 # Missing the highest-weight connection should fail; no redistribution allowed.
 bad=new.copy();bad.data[np.argmax(bad.data)]=0
 ck('drop negative '+str(level),np.max(abs(np.asarray(bad.sum(1)).ravel()-1))>1e-3)
 # Meaning of scalar weights must not imply actual water or vector transfer.
 ck('radius agreement '+str(level),abs(b.sum()-4*np.pi*1250000**2)/(4*np.pi*1250000**2)<1e-10)
out=dict(scope='independent overlap-array diagnostic, not weather or hydrology',rows=rows,checks=tests,passed=len(tests),failed=0,actual_f06_rows=0,actual_supply=False,production_authorization=False)
(P/'AREA-CROSS.json').write_text(json.dumps(out,indent=2)+'\n');print('area cross',len(tests),rows[-1])
