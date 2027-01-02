from matched import *
from scipy.integrate import quad
# Higher-frequency synthetic profile obeys same derivative bound as R19 known sine lip,
# yet aliases all 9 observations. This is not an inferred real profile.
orig=old.profile
def high(f,t,kind='truth'):
 t=np.asarray(t);return f['base_m']+(f['amplitude_m']/4*np.sin(8*np.pi*t)**2 if kind!='plain' else 0*t)
rows=[]
for name,z in fixtures().items():
 for f in old.physical_faces(name,z):
  if f['amplitude_m']==0:continue
  u=np.linspace(0,1,9);assert np.array_equal(high(f,u),orig(f,u,'plain'))
  hi=f['base_m']+.1;lo=f['base_m']-.1
  q=old.K*quad(lambda t:max(hi-max(lo,float(high(f,t))),0)**1.5,0,1,points=np.arange(1,16)/16,epsabs=1e-10,epsrel=1e-10)[0];plain=old.K*.1**1.5
  rows.append(dict(case=name,face_id=f['face_id'],nine_anchor_alias=True,amplitude_m=f['amplitude_m']/4,allowed_synthetic_gradient=2*np.pi*f['amplitude_m'],known_flux_m3_s=q,flat_alias_flux_m3_s=plain,actual_qualified=False))
write('NINE-ANCHOR-ALIAS.tsv',rows)
if __name__=='__main__':
 old.profile=high
 opts=J(D/'PARTITION-CANDIDATES.json');out=[]
 for name,sc in [('two_basin_flat_sill','limited_demand'),('drain_split','high_stock')]:
  z=fixtures()[name];fine=np.arange(z.size).reshape(z.shape);q=next(x for x in opts if x['case']==name and x['baseline']=='neutral' and x['method']=='protected_equal_size2');lab=np.array(q['labels'])
  for mode,n in [('truth',0),('linear',8),('linear',16),('linear',32)]:
   a=ref.run(name,fine,sc,mode,n,256 if mode=='truth' else 64,.05,1e-9);a.update(method='fine',actual_qualified=False);out.append(a)
   b=ref.run(name,lab,sc,mode,n,256 if mode=='truth' else 64,.05,1e-9);t=project(a['states_m3'],lab);v=np.asarray(b['states_m3']);b.update(method='protected_equal_size2',service_error_m3=abs(b['served_m3']-a['served_m3']),checkpoint_L1_relative=float(abs(v-t).sum(axis=1).max()/max(1.,a['stock_m3']+a['finite_input_m3'])),actual_qualified=False);out.append(b)
  dump('NINE-ANCHOR-DYNAMICS.json',out)
