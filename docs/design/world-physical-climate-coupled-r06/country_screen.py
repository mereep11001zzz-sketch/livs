"""Annual diagnostic projection onto existing fixed 177-country ground cells.
Coarse projection is not a new country climate, food supply, or legal geography."""
import numpy as np,csv,pathlib,json
P=pathlib.Path(__file__).resolve().parent;B=P.parent
geo=np.load(B/'livs-minashiro-south-r02/N08-geography-design-r02.npz')
with (B/'livs-history-society-r05/geo-177-crosswalk.tsv').open(encoding='utf-8-sig') as f: countries=list(csv.DictReader(f,delimiter='\t'))
assert len(countries)==177
ix=np.flatnonzero(geo['land'].ravel());owner=geo['territory'].ravel()[ix];z=geo['z'].ravel()[ix]
cnt=np.bincount(owner,minlength=400)
rows=[]
for label in ['ANNUAL10','ANNUAL_GREY10','ANNUAL_SMALLK10']:
 if not (P/f'{label}-audit.json').exists():continue
 audit=json.loads((P/f'{label}-audit.json').read_text())
 assert audit['days_per_run_year']==365
 f=np.load(P/f'{label}-monthly.npz');mdata=f['fields'];H,W=mdata.shape[2:];n=1500//H;co=(ix//3000//n)*W+(ix%3000//n)
 l=f['land'].ravel()[co];h=f['height'].ravel()[co];weights=np.array([31,28,31,30,31,30,31,31,30,31,30,31])/365
 Tc=np.tensordot(weights,mdata[:,0],axes=1).ravel()[co]+.006*(l*h-z)
 rain=mdata[:,7].sum(0).ravel()[co]/l;runoff=mdata[:,8].sum(0).ravel()[co]/l
 sums=[np.bincount(owner,weights=v,minlength=400) for v in (Tc,rain,runoff)]
 for r in countries:
    k=int(r['stable_grid_index']);assert cnt[k]>0
    rows.append({'case':label,'country_id':r['country_id'],'name':r['LIVS_name'],'land_cells':int(cnt[k]),'mean_air_C':round(sums[0][k]/cnt[k],5),'rain_mm':round(sums[1][k]/cnt[k],5),'runoff_mm':round(sums[2][k]/cnt[k],5),'regional_climate_qualified':False})
if rows:
 with (P/'country-annual-screening.tsv').open('w',encoding='utf8',newline='') as f:
    w=csv.DictWriter(f,list(rows[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
print('rows',len(rows),'qualified',False)
