"""Independent Gaussian quadrature readback of each 14d +42d physical segment."""
import numpy as np,json,hashlib,pathlib
root=pathlib.Path(__file__).resolve().parents[1]; d=root/'w118-reference-model'; cases={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for lab in ('EE','LE','EL','LL'):
 a=d/(lab+'-14d'); b=d/(lab+'-cont42d'); segs=[]; snap=None
 for step,dd,days in [(0,a,14),(14,b,42)]:
  q=np.load(dd/'MOST.00000.npz'); s=np.load(dd/'snapshots/MOST_SNAP.00000.npz')
  expected=np.arange(days)*144+143
  assert np.array_equal(q['time'],expected) and np.array_equal(s['time'],expected)
  n,w=np.polynomial.legendre.leggauss(32); i=np.argmin(abs(np.sin(np.deg2rad(q['lat']))[:,None]-n[None,:]),axis=1); w=w[i]
  def avg(x):return np.sum(x.astype('f8').mean(axis=-1)*w,axis=-1)/w.sum()
  pr=avg(q['pr'])*86400000.; e=-avg(q['evap'])*86400000.
  segs.append({'physical_day_start':step+1,'physical_day_end':step+days,'raw_steps':q['time'].tolist(),'precip_mm_sum':float(pr.sum()),'evap_mm_sum':float(e.sum()),'all_finite':bool(np.isfinite(pr).all() and np.isfinite(e).all()),'all_days_positive_P':bool(np.all(pr>0))})
  snap={'day56_end_vapour_kg_m2':float(avg(s['prw'])[-1]),'day56_mean_T2m_C':float(avg(q['tas'])[-1]-273.15),'day56_max_wind_m_s':float(np.hypot(s['ua'][-1],s['va'][-1]).max())}
 rt=json.load(open(d/(lab+'-cont42d-runtime.json'))); assert rt['restart_sha256']==sha(a/'MOST_REST.00000')
 cases[lab]={'segments':segs,'total56_P_mm':sum(x['precip_mm_sum'] for x in segs),'total56_E_mm':sum(x['evap_mm_sum'] for x in segs),'restart_hash_match':True,**snap}
out={'scope':'actual 14 + 42 elapsed physical days; segment-native step coordinate resets; restart SHA matched','cases':cases}
(root/'w118-root/independent-56d-readback.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:{m:v[m] for m in ('total56_P_mm','total56_E_mm','day56_end_vapour_kg_m2','day56_mean_T2m_C','day56_max_wind_m_s')} for k,v in cases.items()},indent=2))
