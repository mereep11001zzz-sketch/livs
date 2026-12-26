#!/usr/bin/env python3
"""Design additional physically motivated moisture corridors from the diagnosed source and topography."""
from pathlib import Path
import heapq,math,json
import numpy as np
P=Path(__file__).resolve().parent;D=P.parent;R=1250
r=json.loads((P/'corridor-review.json').read_text());ledger=np.load(P/'moisture-flux-ledger.npz')
L=ledger['land_fraction'];O=ledger['ocean_fraction'];H,W=L.shape
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180;X,Y=np.meshgrid(lon,lat)
z=np.load(D/'world-elevation-r01/elevation-candidate.npz')
h=np.where(z['landmask'],z['height_m'],0).reshape(H,5,W,5).mean((1,3))/np.maximum(L,1e-12)
def xyz(x,y):
 x,y=np.broadcast_arrays(np.radians(x),np.radians(y));return np.stack([np.cos(y)*np.cos(x),np.cos(y)*np.sin(x),np.sin(y)],-1)
Q=xyz(X,Y)
def dist(lo,la):return 2*R*np.arcsin(np.minimum(1,np.linalg.norm(Q-xyz(lo,la),axis=-1)/2))
def index(lo,la):return int(np.clip((1-math.sin(math.radians(la)))*H/2,0,H-1))*W+int((lo+180)*W/360)%W
e=ledger['ocean_evap']
def route(region,config):
 lo,la=region['target_lon_lat'];d=dist(lo,la)
 # Target nearest robust inland cell in region, not a mixed water cell.
 select=(L>=.95)&(d<=region['radius_km'])
 if not select.any():select=(L>=.50)&(d<=region['radius_km'])
 target=int(np.argmin(np.where(select,d,np.inf)))
 # Consider only source sectors relevant to the diagnosed missing delivery direction.
 if region['id']=='C2-M':sector=(X<lo-6)&(Y>36)&(Y<62)
 elif region['id']=='C4-P':sector=(X>lo-5)&(X<-55)&(Y<38)&(Y>15)
 else:sector=(X>lo+1)&(X<-30)&(Y>-55)&(Y<-20)
 source=(O>.95)&(d>35)&sector&(sum(e[s] for s in config['seasons'])>0.01)
 assert source.any()
 # Spherical center arc + uphill/topographic penalty. This is design accessibility for moist air, not a computed flow.
 scores=np.full(H*W,np.inf);prev=np.full(H*W,-1,np.int32);scores[target]=0;heap=[(0.,target)];end=-1
 q=Q.reshape(-1,3);hf=h.ravel();src=source.ravel()
 while heap:
    value,i=heapq.heappop(heap)
    if scores[i]!=value:continue
    if src[i]:end=i;break
    y,x=divmod(i,W)
    for dy,dx in [(0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)]:
        y2=y+dy;x2=(x+dx)%W
        if y2<0 or y2>=H:continue
        j=y2*W+x2;km=2*R*math.asin(min(1,float(np.linalg.norm(q[i]-q[j]))/2))
        up=max(0,hf[i]-hf[j])
        cost=km*(1+up/650+.28*(hf[i]+hf[j])/4000)
        new=value+cost
        if new<scores[j]:scores[j]=new;prev[j]=i;heapq.heappush(heap,(new,j))
 assert end>=0
 path=[end];i=end
 while prev[i]>=0:i=int(prev[i]);path.append(i)
 return np.array(path,np.int32)
configs={
 'C2-M':{'width_km':85,'speed':3.4,'seasonweights':[.65,.9,1,.35],'seasons':[0,1,2],'reason':'海側からの温帯前線・西風の流入を比較。'},
 'C4-P':{'width_km':135,'speed':8.0,'seasonweights':[.7,1,.65,.15],'seasons':[0,1,2],'reason':'西方高山の雨陰を避け、南東の海からの低層流入を比較。'},
 'C5-S':{'width_km':75,'speed':5.2,'seasonweights':[.5,.45,.6,1],'seasons':[0,2,3],'reason':'混合海陸セルへの依存と東岸の季節性が課題、東方沖からの前線・湿潤流入を比較。'}}
from scipy.spatial import cKDTree
U=np.zeros((4,H,W));V=U.copy();plans=[]
for a in r['targets']:
 if a['id']=='C1-S':
    plans.append({'id':a['id'],'reason':'既存の低地モンスーン経路を保ち、春の始まりと秋の終わりを延長する比較。','monsoon_multiplier_by_season':[.13,1.10,.29,-.95]});continue
 conf=configs[a['id']];path=route(a,conf);ys,xs=np.divmod(path,W);coords=np.c_[lon[xs],lat[ys]]
 q=Q[ys,xs];seg=2*R*np.arcsin(np.clip(np.linalg.norm(np.diff(q,axis=0),axis=-1)/2,0,1));cum=np.r_[0,np.cumsum(seg)]
 # Smooth local direction from multiple path steps, not a single fixed grid direction.
 tang=np.zeros((len(path),2))
 for k in range(len(path)):
    a0=max(0,k-2);a1=min(len(path)-1,k+2);dx=(coords[a1,0]-coords[a0,0]+180)%360-180;dy=coords[a1,1]-coords[a0,1]
    v=np.array([dx*math.cos(math.radians(coords[k,1])),dy]);tang[k]=v/max(np.linalg.norm(v),1e-9)
 d,i=cKDTree(q).query(Q.reshape(-1,3),workers=2);d=(2*R*np.arcsin(np.minimum(d/2,1))).reshape(H,W);i=i.reshape(H,W)
 # Taper at the inland endpoint to avoid pileup; spread across full corridor width.
 weight=np.exp(-.5*(d/conf['width_km'])**2)*(.50+.50*np.clip((cum[-1]-cum[i])/50,0,1))
 for j,w in enumerate(conf['seasonweights']):
    U[j]+=conf['speed']*w*weight*tang[i,0];V[j]+=conf['speed']*w*weight*tang[i,1]
 plans.append({'id':a['id'],'path_lon_lat':coords.tolist(),'path_length_km':float(cum[-1]),'path_max_land_elevation_m':float(h[ys,xs].max()),'source_lon_lat':coords[0].tolist(),'target_lon_lat':coords[-1].tolist(),**conf})
np.savez_compressed(P/'proposed-corridor-winds.npz',u=U,v=V)
(P/'corridor-plan.json').write_text(json.dumps({'status':'three low-uplift candidate pathways plus monsoon shoulder change, actual water ledger will be recomputed; the routes are proposals not traced flow','plans':plans},ensure_ascii=False,indent=2)+'\n')
print(json.dumps([{k:v for k,v in a.items() if k!='path_lon_lat'} for a in plans],ensure_ascii=False))

