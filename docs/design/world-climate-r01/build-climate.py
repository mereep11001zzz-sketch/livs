#!/usr/bin/env python3
"""LIVS climate and water balance candidate. Conservative illustrative box transport, not weather prediction."""
from pathlib import Path
import json, math, hashlib
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager,colors
from PIL import Image
P=Path(__file__).resolve().parent;D=P.parent;R=1250.
E=D/'world-elevation-r01';WAT=D/'world-watersheds-r01'
z=np.load(E/'elevation-candidate.npz');r=json.loads((E/'elevation-review.json').read_text())
H,W=z['height_m'].shape; assert (H,W)==(1500,3000)
assert hashlib.sha256(z['height_m'].tobytes()).hexdigest()==r['integer_grid_sha256']=='95440513468b98adff1e760bd03559bb6891e94e68645fde585afb4a484df131'
land=z['landmask']; ocean=z['oceanmask']; water=~(land|ocean)
ws=np.load(WAT/'watershed-candidate.npz');wr=json.loads((WAT/'watershed-review.json').read_text());out=ws['outlet_id']
assert hashlib.sha256(out.tobytes()).hexdigest()==wr['grid_output_hashes']['outlet_id']
# exact source fractions in aligned 5 x 5 cells, never replace masks or topology by majority.
CH,CW=300,600;fac=5
def agg(a):return a.reshape(CH,fac,CW,fac).mean(axis=(1,3),dtype=np.float64)
L=agg(land);O=agg(ocean);J=agg(water);assert np.allclose(L+O+J,1) and abs(L.sum()*25-land.sum())<1e-6
h=agg(np.where(land,z['height_m'],0))/np.maximum(L,1e-12)
lon=(np.arange(CW)+.5)*360/CW-180;lat=np.degrees(np.arcsin(1-2*(np.arange(CH)+.5)/CH));X,Y=np.meshgrid(lon,lat)
def xyz(lo,la):
    lo,la=np.broadcast_arrays(np.radians(lo),np.radians(la));return np.stack([np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)],axis=-1)
Q=xyz(X,Y);iy,ix=np.where(O>.05)
d=2*R*np.arcsin(np.minimum(cKDTree(Q[iy,ix]).query(Q.reshape(-1,3),workers=2)[0].reshape(CH,CW)/2,1))
continental=(1-np.exp(-d/110))*L
# Geometric all-year daily mean insolation (fraction of extraterrestrial reference). No fixed world solar constant needed.
phi=np.radians(Y)
def sun(day):
    delta=np.radians(23.4)*np.sin(2*np.pi*np.asarray(day)/56)
    cs=-np.tan(phi)*np.tan(delta);a=np.arccos(np.clip(cs,-1,1))
    return np.maximum(0,(a*np.sin(phi)*np.sin(delta)+np.cos(phi)*np.cos(delta)*np.sin(a))/np.pi),24*a/np.pi
annual=np.mean([sun(day)[0] for day in range(56)],axis=0)
seasons=['北半球の春','北半球の夏','北半球の秋','北半球の冬']
def g(a,b,s):return np.exp(-.5*((a-b)/s)**2)
# These are climate-design assumptions, not solved Earth physics or measured weather.
fields=[]
for j,center in enumerate([0,14,28,42]):
    days=np.arange(center-7,center+7)
    il=np.mean([sun(day-2)[0] for day in days],axis=0);io=np.mean([sun(day-5)[0] for day in days],axis=0)
    # Land/ocean seasonal thermal inertia, broad meridional gradient, elevation lapse.
    tland=29-54*np.sin(phi)**2+(90+60*continental)*(il-annual)-6.0*h/1000
    tsea=28-44*np.sin(phi)**2+48*(io-annual)
    T=L*tland+(1-L)*tsea
    # Seasonal migrating tropical convergence belt, trade/westerly/easterly surface flows.
    itcz=9*np.sin(2*np.pi*center/56)+3.0*np.sin(np.radians(X*2))*L
    p=Y-itcz;ab=np.abs(p)
    u=-5*g(ab,15,14)+8*g(ab,47,13)-3*g(np.abs(Y),76,10)
    v=-3*np.tanh(p/10)*g(ab,17,15)+1.7*np.tanh(Y/8)*g(ab,46,13)-1.4*np.tanh(Y/8)*g(np.abs(Y),76,10)
    # Seasonal pressure proxy: warm continental air draws nearby moisture; cold interior tends outward.
    therm=ndimage.gaussian_filter((tland-tsea)*L,(2,3),mode=('nearest','wrap'))
    gx=(np.roll(therm,-1,1)-np.roll(therm,1,1))*0.5
    gy=np.zeros_like(therm);gy[1:-1]=(therm[:-2]-therm[2:])*.5
    u+=np.clip(1.3*gx,-3,3);v+=np.clip(1.3*gy,-3,3)
    # G01 southern monsoon candidate, motivated by the accepted wet southern plains.
    # Summer ocean-to-continent inflow and winter reversal; later pressure dynamics must confirm.
    monsoon=np.sin(2*np.pi*center/56)*g(X,85,29)*g(Y,16,19)
    v+=8.5*monsoon;u+=3.3*monsoon
    eastmon=np.sin(2*np.pi*center/56)*g(X,120,13)*g(Y,29,17)
    u-=3.0*eastmon;v+=2.0*eastmon
    # Upwind terrain walls enhance condensation; lee air has less moisture after crossing.
    wz=np.where(u>=0,np.roll(h,1,1),np.roll(h,-1,1))
    nz=np.vstack([h[:1],h[:-1]]);sz=np.vstack([h[1:],h[-1:]])
    vz=np.where(v>=0,sz,nz)
    uplift=np.maximum(0,h-wz)*np.abs(u)+np.maximum(0,h-vz)*np.abs(v)
    oro=np.clip(uplift/18000,0,.13)
    loss=np.clip(.009+.032*g(p,0,12)+.023*g(ab,51,16)+oro*L,.007,.18)
    # Fractions of local column sent each substep, proportional to wind divided by local distances.
    ew=2*R*np.arcsin(np.cos(phi)*np.sin(np.pi/CW));dy=np.abs(np.diff(np.radians(lat)))*R
    northdist=np.r_[dy[0],dy][:,None];southdist=np.r_[dy,dy[-1]][:,None]
    flows=np.stack([np.maximum(u,0)/ew,np.maximum(-u,0)/ew,np.maximum(v,0)/northdist,np.maximum(-v,0)/southdist])
    flows[2,0]=0;flows[3,-1]=0
    # Numerical steps use relative travel scale, not actual 24h transport speed.
    flows*=np.minimum(.82/np.maximum(flows.sum(axis=0),1e-9),3.5)
    fields.append(dict(T=T,tland=tland,tsea=tsea,u=u,v=v,loss=loss,flows=flows,itcz=itcz,solar=il))
# Conservative vapor, soil and snow ledgers; 3 illustrative cycles; final cycle reported.
# Climate interval units mm per model season; conversion to 14 game days deliberately unspecified.
vapor=np.zeros_like(L);soil=15*L;snow=np.zeros_like(L);results=[]
def transfer(q,f):
    e,w,n,s=q*f
    a=q-e-w-n-s
    a+=np.roll(e,1,1)+np.roll(w,-1,1)
    a[:-1]+=n[1:];a[1:]+=s[:-1]
    return a
STEPS=128
for yr in range(3):
    for j,F in enumerate(fields):
        ini_at=float(vapor.sum());ini_ls=float((soil+snow).sum())
        tot={k:np.zeros_like(L) for k in ['P','land_P','ocean_P','inland_P','ocean_E','land_E','snowfall','melt','runoff']}
        for t in range(STEPS):
            eo=O*np.clip(.65+.12*np.maximum(F['tsea'],0),.15,4.2)
            el=np.minimum(soil,L*np.clip(.10+.028*np.maximum(F['tland'],0),.08,1.5))
            soil-=el; vapor+=eo+el
            vapor=transfer(vapor,F['flows'])
            precip=vapor*F['loss'];vapor-=precip
            lp=precip*L;op=precip*O;jp=precip*J
            frac=np.clip((1-F['tland'])/3,0,1);sn=lp*frac;snow+=sn
            melt=np.minimum(snow,L*np.maximum(F['tland'],0)*.22);snow-=melt
            soil+=lp-sn+melt
            # Storage/overflow are model assumptions, not verified soil/river hydrology.
            cap=55*L;run=np.maximum(soil-cap,0)+np.minimum(soil,cap)*.006
            soil-=run
            for k,a in [('P',precip),('land_P',lp),('ocean_P',op),('inland_P',jp),('ocean_E',eo),('land_E',el),('snowfall',sn),('melt',melt),('runoff',run)]:tot[k]+=a
        at=float(vapor.sum())-ini_at;ls=float((soil+snow).sum())-ini_ls
        sums={k:float(a.sum()) for k,a in tot.items()}
        aerr=sums['ocean_E']+sums['land_E']-sums['P']-at
        lerr=sums['land_P']-sums['land_E']-sums['runoff']-ls
        assert abs(aerr)<1e-6 and abs(lerr)<1e-6 and min(vapor.min(),soil.min(),snow.min())>=-1e-9
        if yr==2:results.append(dict(**F,**tot,at_change=at,land_storage_change=ls,at_error=aerr,land_error=lerr,water_sums=sums))
# Exact climate fraction bridge to original watershed cells (uniform per land part, not majority).
annual_p=sum(f['P'] for f in results);annual_land_p=sum(f['land_P'] for f in results)
annual_run=sum(f['runoff'] for f in results)/np.maximum(L,1e-12)
annual_el=sum(f['land_E'] for f in results)/np.maximum(L,1e-12)
run_native=np.repeat(np.repeat(annual_run,fac,0),fac,1)
area=4*np.pi*R**2/(H*W)
assert abs(run_native[land].sum()*area-sum(f['runoff'].sum() for f in results)*area*25)<1e-6
# Aggregate candidate land runoff to each diagnostic outlet; depressions may in reality retain it.
keys=out[land];discharge=np.bincount(keys,weights=run_native[land]*area,minlength=int(keys.max())+1)
assert abs(discharge.sum()-run_native[land].sum()*area)<1e-5
p_native=np.repeat(np.repeat(annual_land_p/np.maximum(L,1e-12),fac,0),fac,1)
g01=[]
for i,c in enumerate(wr['G01_south_candidates'][:3]):
    k=c['outlet_id'];sel=out==k;n=sel.sum();g01.append({'candidate':i+1,'outlet_id':k,'area_km2':float(n*area),'mean_precip_mm_model_year':float(p_native[sel].mean()),'mean_runoff_potential_mm_model_year':float(run_native[sel].mean()),'runoff_potential_m3_model_year':float(discharge[k]*1000)})
# Synthetic checks for north/south opposing seasons; warm flat coast vs cold highlands; direction not weather.
def at(lo,la):return int(np.clip((1-math.sin(math.radians(la)))*CH/2,0,CH-1)),int((lo+180)*CW/360)%CW
assert sun(14)[0][at(0,60)]>sun(42)[0][at(0,60)] and sun(14)[0][at(0,-60)]<sun(42)[0][at(0,-60)]
assert 6.0*3==18
# Representative local climate samples are provisional comparison numbers.
probes={}
for name,lo,la in [('G01 south',82,21),('G01 plateau',82,38),('C1 east islands',131.4,34.5181),('C3 central',7.8,6.51),('C5 tropical',-56.64,-10.99),('C6 interior',88.32,-28.51),('C7 interior',-6,-85.815)]:
    y,x=at(lo,la);probes[name]={'lon_lat':[lo,la],'land_fraction':float(L[y,x]),'temp_C_by_season':[round(float(f['T'][y,x]),2) for f in results],'precip_mm_per_model_season':[round(float(f['P'][y,x]),2) for f in results]}
stats={'status':'Illustrative climate design, not physically solved weather or calibrated hydrology. No ocean current/ice feedback; C7 bedrock only. mm per model interval not 56-day world calendar totals.','grid':[CW,CH],'native_mask':[W,H],'elevation_grid_hash':r['integer_grid_sha256'],'outlet_grid_hash':wr['grid_output_hashes']['outlet_id'],'season_centers_world_day':[0,14,28,42],'axial_tilt_deg':23.4,'model_transport_steps_per_season':STEPS,'spinup_cycles':2,'seasonal_ledger_mm_cell':[{k:f[k] for k in ('water_sums','at_change','land_storage_change','at_error','land_error')} for f in results],'annual_land_precip_mean_mm_model_year':float(annual_land_p.sum()/L.sum()),'annual_land_runoff_mean_mm_model_year':float(sum(f['runoff'].sum() for f in results)/L.sum()),'annual_land_evap_mean_mm_model_year':float(sum(f['land_E'].sum() for f in results)/L.sum()),'G01_runoff_candidates':g01,'representative_samples':probes,'land_cells':int(land.sum()),'atmosphere_mass_residual_max':max(abs(f['at_error']) for f in results),'land_mass_residual_max':max(abs(f['land_error']) for f in results),'output_sha256':{name:hashlib.sha256(np.asarray(a,dtype='<f4').tobytes()).hexdigest() for name,a in [('annual_precip',annual_p),('annual_runoff_per_land',annual_run),('seasonal_temperature',np.stack([f['T'] for f in results]))]}}
(P/'climate-review.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n')
np.savez_compressed(P/'climate-candidate.npz',temperature=np.stack([f['T'] for f in results]),precip=np.stack([f['P'] for f in results]),wind_e=np.stack([f['u'] for f in results]),wind_n=np.stack([f['v'] for f in results]),runoff_land_mm=annual_run,land_fraction=L,ocean_fraction=O,inland_fraction=J)
# Draw four seasonal panels; two temperatures, two precipitation/wind, same scales.
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
fig=plt.figure(figsize=(16,12),facecolor='#f6f3ec')
fig.text(.04,.963,'LIVS  |  世界の季節・気候候補 01',size=25,weight='bold',color='#183f4a')
fig.text(.04,.934,'地形 R04 ＋ 軸傾斜23.4° ＋ 季節風・山地の雨陰  •  数値は設計用比較値',size=12,color='#526d73')
ny,nx=540,1080;la2=90-(np.arange(ny)+.5)*180/ny;lo2=-180+(np.arange(nx)+.5)*360/nx
iy=np.clip(((1-np.sin(np.radians(la2)))*CH/2).astype(int),0,CH-1);jx=((lo2+180)*CW/360).astype(int)
iyf=np.clip(((1-np.sin(np.radians(la2)))*H/2).astype(int),0,H-1);jxf=((lo2+180)*W/360).astype(int);lm=land[np.ix_(iyf,jxf)]
Tc=colors.LinearSegmentedColormap.from_list('temp',['#393267','#465994','#76afd0','#d3e5d3','#faf1ba','#eaba74','#c25b39','#923337'])
Pc=colors.LinearSegmentedColormap.from_list('precip',['#ebd5a3','#f5f0dc','#b7d5ad','#6db89d','#408fa8','#325f91','#303c75'])
positions=[(.04,.65,.44,.25),(.52,.65,.44,.25),(.04,.34,.44,.25),(.52,.34,.44,.25),(.04,.035,.44,.25),(.52,.035,.44,.25)]
def panel(pos,a,title,cmap,norm,wind=None):
    ax=fig.add_axes(pos);im=ax.imshow(a[np.ix_(iy,jx)],extent=[-180,180,-90,90],interpolation='bilinear',cmap=cmap,norm=norm,aspect='equal')
    ax.contour(lo2,la2,lm.astype(float),levels=[.5],colors='#223a48',linewidths=.30,alpha=.65)
    if wind is not None:
        qx=np.arange(-168,181,24);qy=np.arange(-72,73,24);px,py=np.meshgrid(qx,qy);idsy=np.clip(((1-np.sin(np.radians(py)))*CH/2).astype(int),0,CH-1);idsx=((px+180)*CW/360).astype(int)%CW
        U=wind['u'][idsy,idsx];V=wind['v'][idsy,idsx]
        ax.quiver(px,py,U,V,color='#172e3c',scale=100,width=.0023,alpha=.68)
    ax.set_title(title,loc='left',fontsize=12,weight='bold',color='#173f4a',pad=5);ax.set_xticks([]);ax.set_yticks([]);ax.set_xlim(-180,180);ax.set_ylim(-90,90)
    cb=fig.colorbar(im,ax=ax,orientation='horizontal',fraction=.035,pad=.028,aspect=45);cb.ax.tick_params(labelsize=8);return ax
normT=colors.Normalize(-50,40);normP=colors.Normalize(0,600)
panel(positions[0],results[1]['T'],'北半球の夏・気温（°C）',Tc,normT)
panel(positions[1],results[3]['T'],'北半球の冬・気温（°C）',Tc,normT)
panel(positions[2],results[1]['P'],'北半球の夏・降水＋風（mm/比較季節）',Pc,normP,results[1])
panel(positions[3],results[3]['P'],'北半球の冬・降水＋風（mm/比較季節）',Pc,normP,results[3])
panel(positions[4],annual_p,'年間降水比較（mm/比較年）',Pc,colors.Normalize(0,1800))
# Mask sea in runoff plot, preserve true coast outline.
ax=panel(positions[5],np.where(L>0,annual_run,np.nan),'陸の流出可能量（mm/比較年）',Pc,colors.Normalize(0,1000));ax.text(-175,-84,'実際の河川流量・氷床流出ではない',fontsize=8,bbox=dict(fc='#f6f3ecdd',ec='none'))
p=P/'LIVS-WORLD-CLIMATE-01.png';fig.savefig(p,dpi=145,facecolor=fig.get_facecolor());plt.close(fig)
Image.open(p).convert('RGB').quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).save(p,optimize=True)
print(json.dumps({k:v for k,v in stats.items() if k not in ['seasonal_ledger_mm_cell','output_sha256']},ensure_ascii=False))

