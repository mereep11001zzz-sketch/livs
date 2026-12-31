from pathlib import Path
import csv,json,numpy as np,collections
P=Path(__file__).resolve().parent
rs=list(csv.DictReader((P/'geo-177-crosswalk.tsv').open(),delimiter='\t'))
codes={int(r['stable_grid_index']):r['country_id'] for r in rs}
f=np.load(P/'geo-source/territory.npz');A=f['territorial_index_candidate'].astype(np.int64);L=f['physical_land_candidate']
cnt=collections.Counter()
for u,v,m in [(A,np.roll(A,-1,axis=1),L&np.roll(L,-1,axis=1)),(A[:-1],A[1:],L[:-1]&L[1:])]:
 z=m&(u!=v);a,b=np.minimum(u[z],v[z]),np.maximum(u[z],v[z]);k,n=np.unique(a*1000+b,return_counts=True)
 for i,j in zip(k,n):cnt[divmod(int(i),1000)]+=int(j)
out=[]
unresolved={r['country_id'] for r in rs if r['original_continent_label']=='未確定'}
for (a,b),n in sorted(cnt.items()):
 x,y=codes.get(a,f'OTHER-{a}'),codes.get(b,f'OTHER-{b}')
 if x in unresolved or y in unresolved:
  out.append(dict(from_grid=a,to_grid=b,from_id=x,to_id=y,edge_count=n,political_border_adopted=False,actual_crossing_verified=False))
with (P/'geo-unresolved-contact-edges.tsv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(out[0]),delimiter='\t');w.writeheader();w.writerows(out)
print(*[r for r in out if r['from_id'] in ('P005','P011','P012','P015','P017','P111','P117','P023') or r['to_id'] in ('P005','P011','P012','P015','P017','P111','P117','P023')],sep='\n')
