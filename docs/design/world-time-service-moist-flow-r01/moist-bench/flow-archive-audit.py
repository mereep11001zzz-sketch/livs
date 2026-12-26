"""No flow implementation imports: independently re-read W126 raw state arrays via W125 EOS."""
from pathlib import Path
from hashlib import sha256
import sys,json,numpy as np
P=Path(__file__).resolve().parent;F=P.parent/'w126-moist-flow';sys.path.insert(0,str(P.parent/'w125-moist'));import moist
A=np.load(F/'traces.npz',allow_pickle=False);report=json.loads((F/'review.json').read_text())
gates={};rows={}
def check(n,b,val):gates[n]={'pass':bool(b),'value':val}
def rel(a,b):return float(np.max(abs(a-b)/np.maximum(1,abs(b))))
for nz,nx in [(8,16),(16,32)]:
 key=f'moist_{nz}x{nx}';z=(np.arange(nz)[:,None]+.5)*1600/nz;cell=3200/nx*1600/nz;T=[]
 for st in ['initial','end']:
  k=key+'_'+st;U=A[k];M,mx,mz,E,tag,W=np.moveaxis(U,-1,0);d=M-W;K=(mx*mx+mz*mz)/(2*M);GPE=M*9.81*z;Iabs=E-K-GPE;I=Iabs-d*moist.CVD*moist.T0;eq=moist.equilibrium(d,W,I)
  phase=np.stack([d,eq['v'],eq['l'],eq['i']],-1);err=[rel(phase,A[k+'_phase']),rel(eq['T'],A[k+'_T']),rel(eq['p'],A[k+'_p'])]
  C=np.array([M,d,W,eq['v'],eq['l'],eq['i'],E,K,GPE,Iabs]).sum(axis=(1,2))*cell;T.append(C)
  tr=A[key+'_series'][0 if st=='initial' else -1];serror=rel(C,tr[1:11]);rms=float(np.sqrt(np.mean((mz/M)**2)));check(k+'_state',max(err)<1e-11 and np.isfinite(U).all() and np.all(d>0) and np.all(W>=0) and np.all((tag>=0)&(tag<=M)) and eq['RH'].max()<=1+1e-10 and serror<1e-10 and abs(rms-tr[13])<1e-10,[*err,serror,rms])
  rows[k]={'mass_water_energy':C[[0,2,6]].tolist(),'temperature_K':[float(eq['T'].min()),float(eq['T'].max())],'condensate_kg_per_unit_depth':float(C[4]+C[5]),'tag_total':float(tag.sum()*cell),'rms_w_mps':rms}
 C0,C1=T;series=A[key+'_series'];resid=rel(C1[[0,1,2,6]],C0[[0,1,2,6]]);tag0=rows[key+'_initial']['tag_total'];tag1=rows[key+'_end']['tag_total'];phaseclose=float(abs(C1[3]-C0[3]+series[-1,11]-series[-1,12]));serclose=rel(series[:,1:11][:,[0,1,2,6]],np.broadcast_to(C0[[0,1,2,6]],(len(series),4)))
 check(key+'_conservation',max(resid,serclose,abs(tag1-tag0)/max(1,abs(tag0)))<1e-12 and phaseclose<1e-6,[resid,serclose,phaseclose,float(abs(tag1-tag0)/max(1,abs(tag0)))])
 check(key+'_phase_ledger',np.all(np.diff(series[:,11:13],axis=0)>=-1e-12) and series[-1,11]>1 and series[-1,12]>1 and np.max(abs(series[:,4:7].sum(1)-series[:,3]))<1e-7,[float(series[-1,11]),float(series[-1,12]),float(C1[3]-C0[3])])
U=A['dry_final'];B=A['dry_B_final'];U0=A['dry_initial'];check('dry_archived_B_exact',np.all(U[...,5]==0) and rel(U[...,:5],B)<1e-10,[bool(np.array_equal(U[...,:5],B)),rel(U[...,:5],B)])
B125=np.load(P.parent/'w125-air-regression/traces.npz');prev='hllc_2_rk2_unstable_24x48_0p045_54';prev0=B125[prev+'_initial'];prev1=B125[prev+'_end'];check('dry_W125_original_archive',rel(U0[...,:5],prev0)<1e-10 and rel(U[...,:5],prev1)<1e-10,[bool(np.array_equal(U0[...,:5],prev0)),bool(np.array_equal(U[...,:5],prev1)),rel(U[...,:5],prev1)])
check('trace_hash',sha256((F/'traces.npz').read_bytes()).hexdigest()==report['trace_sha256'],report['trace_sha256'])
result={'checks':gates,'passed':sum(g['pass'] for g in gates.values()),'total':len(gates),'source_trace_sha256':report['trace_sha256'],'cases':rows,'limitations':'Gross phase conversion is aggregate residual from numerical advected phase ledger, not observed microphysics. No precipitation. Independent EOS uses previously independent W125 moist module, not flow.py.'}
(P/'flow-archive-audit.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(result['passed'],result['total']);print({k:v for k,v in gates.items() if not v['pass']});print(json.dumps(rows,indent=2))
