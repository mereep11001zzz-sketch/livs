"""Shared physical-mass-axis CDF distance for both representations.
Normalize counts and mass separately to isolate shape from total number/mass."""
import json,numpy as np
def cdf_distance(x,w,y,v):
 x=np.asarray(x);w=np.asarray(w);y=np.asarray(y);v=np.asarray(v)
 a=np.r_[x,y];d=np.r_[w/w.sum(),-v/v.sum()];i=np.argsort(a,kind='stable')
 return np.sum(np.abs(np.cumsum(d[i])[:-1])*np.diff(a[i]))
def main():
 k=np.arange(1,257,dtype=float);ref=(5/6)**(k-1)/36
 rows=[]
 for name in ('box','pivot'):
  data=json.load(open(name+'-results.json'))
  with np.load(name+'-profiles.npz') as z:
   for r in data:
    key=r['key'];n=z[key+'-N'];m=z[key+'-M'];mask=n>0;x=m[mask]/n[mask]
    rows.append(dict(representation=name,key=key,grid=r['grid'],method=r['method'],dt=r['dt'],number_CDF_W1_over_mean=cdf_distance(x,n[mask],k,ref)/6,mass_CDF_W1_over_mass_weighted_mean=cdf_distance(x,m[mask],k,ref*k)/11))
 json.dump(rows,open('projection-comparison.json','w'),indent=2)
 for r in rows:
  if r['method']==4 and r['dt']==.0625:print(r)
if __name__=='__main__':main()
