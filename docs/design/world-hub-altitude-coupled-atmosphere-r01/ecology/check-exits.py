import pathlib,json,numpy as np
b=pathlib.Path('w118-recovered/terrain-base');o=pathlib.Path('w120-ecology')
Z={n:np.fromfile(b/f'{n}-z.bin','<i2') for n in ['K5','Hmix','Hstrict']};L=np.fromfile(b/'D-land.bin','u1').astype(bool);T=np.load('w118-recovered/ecology-source/territorial-allocation-candidate.npz')['territorial_index_candidate'].ravel();h=json.load(open('w120-terrain/hub-screen-ledger.json'))
rows=[]
for q in h:
 i=q['cell_id'];r,c=divmod(i,3000);g={n:[] for n in Z};gs={n:[] for n in Z}
 for dr,dc in [(0,1),(0,-1),(1,0),(-1,0)]:
  rr=r+dr;cc=(c+dc)%3000;j=rr*3000+cc
  if rr<0 or rr>=1500 or not L[j]:continue
  a=np.arcsin(1-2*(r+.5)/1500);a2=np.arcsin(1-2*(rr+.5)/1500);ds=2500000*np.arcsin(np.sqrt(np.sin((a2-a)/2)**2+np.cos(a)*np.cos(a2)*np.sin(dc*np.pi/3000)**2))
  for n,z in Z.items():
   grad=100*abs(int(z[i])-int(z[j]))/ds;g[n].append(grad)
   if T[i]==T[j]:gs[n].append(grad)
 rows.append({'hub_id':q['hub_id'],'cell_id':i,'screened':q['screened'],'any_land':{n:min(v) if v else None for n,v in g.items()},'same_owner_land':{n:min(v) if v else None for n,v in gs.items()},'height_m':{n:int(z[i]) for n,z in Z.items()}})
def good(row,key,n,v):return row[key][n] is not None and row[key][n]<=v
summary={}
for key in ['any_land','same_owner_land']:
 for n in ['Hmix','Hstrict']:
  summary[key+'_'+n]={}
  for v in [6,12]:
   summary[key+'_'+n][str(v)]={'K5_good':sum(good(r,key,'K5',v) for r in rows),'new_good':sum(good(r,key,n,v) for r in rows),'lost_old_good_ids':[r['hub_id'] for r in rows if good(r,key,'K5',v) and not good(r,key,n,v)],'newly_good_count':sum(not good(r,key,'K5',v) and good(r,key,n,v) for r in rows)}
six=[r for r in rows if r['screened'] and good(r,'any_land','K5',6)];assert len(six)==6
assert all(r['height_m']['K5']==r['height_m']['Hstrict'] for r in six)
(o/'all-hubs-exit-screen.json').write_text(json.dumps({'summary':summary,'six_screened_old_good_hubs':[r['hub_id'] for r in six],'rows':rows,'limits':'Native 4-neighbor grade proxy, not actual roads or facility design.'},indent=2,default=lambda v:v.item())+'\n');print(summary)
