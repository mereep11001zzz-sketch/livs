import json,hashlib,pathlib,heapq,numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
j=json.load(open('pilot-network.json'));summary={'status':'synthetic network invariants and shortest path probes only, no facility capacity','network_sha256':hashlib.sha256(pathlib.Path('pilot-network.json').read_bytes()).hexdigest(),'pilots':[]}
fig,axs=plt.subplots(2,3,figsize=(17,11))
routes=[]
for p,ax in zip(j['pilots'],axs.ravel()):
 N={x['id']:x for x in p['nodes']};E=p['edges'];assert len(N)==len(p['nodes']) and len({e['id'] for e in E})==len(E)
 assert all(N[r]['valid_land_territory_catchment'] for r in p['residential']+list(p['facilities'].values())+['HISTORIC'])
 assert len(set((min(e['from'],e['to']),max(e['from'],e['to'])) for e in E))==len(E)
 for e in E:
  assert e['from'] in N and e['to'] in N and e['from']!=e['to'] and 0<e['horizontal_length_m']<=100.001 and e['length_m']>=e['horizontal_length_m']-1e-5 and e['length_K5_m']>=e['horizontal_length_m']-1e-5
  assert all(np.isfinite(e[k]) for k in ['length_m','length_K5_m','max_grade_pct','max_grade_K5_pct'])
  assert (not e['road_ok'] or e['walk_ok']) and (not e['road_K5_ok'] or e['walk_K5_ok'])
  assert (not e['walk_ok'] or e['max_grade_pct']<=12+1e-8) and (not e['road_ok'] or e['max_grade_pct']<=6+1e-8)
  assert (not e['walk_K5_ok'] or e['max_grade_K5_pct']<=12+1e-8) and (not e['road_K5_ok'] or e['max_grade_K5_pct']<=6+1e-8)
  assert e['bus_ok']==e['road_ok'] and e['bus_K5_ok']==e['road_K5_ok']
 mode={}
 for terrain,walk,road,length in [('Hstrict','walk_ok','road_ok','length_m'),('K5','walk_K5_ok','road_K5_ok','length_K5_m')]:
  for mn,flag in [('walk',walk),('road',road)]:
   G={n:[] for n in N}
   for e in E:
    if e[flag]:G[e['from']].append((e['to'],e[length],e['id']));G[e['to']].append((e['from'],e[length],e['id']))
   probes=0;connected=0
   for src in p['residential']+(['HISTORIC'] if p['alternate_service'] else []):
    dsts=list(p['facilities'].values()) if src!='HISTORIC' else ['ALT']
    ds={src:0};prev={};q=[(0,src)]
    while q:
     d,u=heapq.heappop(q)
     if d!=ds[u]:continue
     for v,w,e in G[u]:
      z=d+w
      if z<ds.get(v,float('inf')):ds[v]=z;prev[v]=(u,e);heapq.heappush(q,(z,v))
    for d in dsts:
     probes+=1;ok=d in ds;connected+=ok;path=[];edgeids=[]
     if ok:
      u=d
      while u!=src:
       path.append(u);u,e=prev[u];edgeids.append(e)
      path.append(src);path.reverse();edgeids.reverse()
     routes.append({'hub_id':p['hub_id'],'terrain':terrain,'mode':mn,'origin':src,'destination':d,'reachable':ok,'length_m':ds.get(d),'node_path':path,'edge_ids':edgeids})
   mode[terrain+'_'+mn]={'connected':connected,'probes':probes}
 # plot only small district geometry at original anchor; each color is grade eligibility in Hstrict.
 grid=[x for x in N.values() if x['role'] not in ('ALT','ALT_ROUTE')]
 cs=ax.scatter([x['x_m'] for x in grid],[x['y_m'] for x in grid],c=[x['z_m'] for x in grid],cmap='terrain',s=25,zorder=1)
 for flag,color,name in [(lambda e:e['road_ok'],'#2a6f37','road eligible'),(lambda e:e['walk_ok'] and not e['road_ok'],'#d68b13','walk only'),(lambda e:not e['walk_ok'],'#ae2437','blocked')]:
  seg=[[(N[e['from']]['x_m'],N[e['from']]['y_m']),(N[e['to']]['x_m'],N[e['to']]['y_m'])] for e in E if e['geometry_class']=='district' and flag(e)]
  ax.add_collection(LineCollection(seg,colors=color,linewidths=.9,alpha=.68,label=name,zorder=2))
 for name in p['residential']+list(p['facilities'].values())+['HISTORIC']:
  x=N[name];ax.scatter(x['x_m'],x['y_m'],s=54,facecolor='white',edgecolor='black',zorder=3);ax.annotate(name,(x['x_m'],x['y_m']),xytext=(4,5),textcoords='offset points',fontsize=8,zorder=4,bbox=dict(facecolor='white',alpha=.65,edgecolor='none',pad=0))
 ax.set_title(p['hub_id']+f" | Hstrict road {mode['Hstrict_road']['connected']}/{mode['Hstrict_road']['probes']}");ax.set_xlim(-670,670);ax.set_ylim(-670,670);ax.set_aspect('equal');ax.set_xlabel('East m');ax.set_ylabel('North m');fig.colorbar(cs,ax=ax,shrink=.7,label='Synthetic height m')
 summary['pilots'].append({'hub_id':p['hub_id'],'nodes':len(N),'edges':len(E),'valid_role_probes':True,'old_population_urban':p['old_population_urban'],'path_probe_counts':mode,'alternate':p['alternate_service'] is not None})
fig.suptitle('WORLD123 | Synthetic 100m metric district graphs from Hstrict native terrain');fig.text(.5,.015,'Green road grade ≤6% • amber walk only ≤12% • red blocked • actual synthetic paths, no verified fine DEM or constructed facility',ha='center');fig.tight_layout(rect=(0,.035,1,.96));fig.savefig('LIVS-WORLD123-pilot-districts.png',dpi=140);plt.close(fig)
pathlib.Path('pilot-path-probes.json').write_text(json.dumps(routes,separators=(',',':')));summary['route_probe_count']=len(routes);summary['checks_pass']=True;pathlib.Path('pilot-network-review.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
