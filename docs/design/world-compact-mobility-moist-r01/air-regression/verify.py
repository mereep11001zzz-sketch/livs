"""Independent archived-array readback of physical variables and history."""
from pathlib import Path
import json,hashlib,numpy as np
P=Path(__file__).resolve().parent
d=json.loads((P/'review.json').read_text());z=np.load(P/'traces.npz')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(P/'traces.npz')==d['trace_sha256']
assert all(sha(P/k)==v for k,v in d['source_sha256'].items())
R=287.05;cp=1004.;cv=cp-R;gamma=cp/cv;g=9.81
errors=[];checks=[]
for r in d['cases']:
    k=r['key'];nz=r['nz'];nx=r['nx'];a=z[k+'_initial'];b=z[k+'_end'];s=z[k+'_series']
    assert a.shape==b.shape==(nz,nx,5) and np.isfinite(a).all() and np.isfinite(b).all()
    zz=(np.arange(nz)+.5)*(2400/nz);dA=2400/nz*4800/nx
    def calc(U):
        rho,mx,mz,E,Q=np.moveaxis(U,-1,0);u=mx/rho;w=mz/rho;p=(gamma-1)*(E-.5*rho*(u*u+w*w)-rho*g*zz[:,None]);T=p/(R*rho);q=Q/rho
        assert rho.min()>0 and p.min()>0 and T.min()>0 and q.min()>=0 and q.max()<=1
        return w, np.array([rho.sum(),Q.sum(),E.sum()])*dA, [.5*float((rho*(u*u+w*w)).sum())*dA,float((rho*g*zz[:,None]).sum())*dA,float((p/(gamma-1)).sum())*dA]
    w0,sum0,e0=calc(a);w1,sum1,e1=calc(b)
    assert abs(s[0,0])<1e-14 and abs(s[-1,0]-r['duration'])<1e-12
    rms=float(np.sqrt(np.mean(w1*w1)));mode=float(np.sum(w0*w1)/np.sum(w0*w0))
    err=max(abs(rms-r['rms_w_end']),abs(mode-r['mode_end']));errors.append(err)
    totals=np.stack([s[:,9],s[:,10],s[:,8]],axis=1);dh=np.max(abs(totals-totals[0])/abs(totals[0]),axis=0)
    split_residual=abs(sum1[2]-sum(e1))/sum1[2]
    checks.append({'key':k,'readback_rms_m_s':rms,'readback_mode':mode,'relative_series_M_Q_E':dh.tolist(),'relative_end_M_Q_E':(abs(sum1-sum0)/sum0).tolist(),'relative_KE_G_U_identity':split_residual})
assert max(errors)<1e-13 and max(max(r['relative_series_M_Q_E']) for r in checks)<1e-12
assert max(r['relative_KE_G_U_identity'] for r in checks)<1e-12
(P/'independent-audit.json').write_text(json.dumps({'source_and_archive_sha':True,'pairs':len(checks),'max_recomputed_metric_abs_error':max(errors),'checks':checks},indent=2)+'\n')
print('archive audit',len(checks),'pairs',max(errors),flush=True)
