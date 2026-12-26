#!/usr/bin/env python3
"""LIVS surface circulation and paired climate sensitivity. Diagnostic, not real ocean dynamics."""
from pathlib import Path
import hashlib,json,math
import numpy as np
from scipy import sparse,ndimage
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager,colors
from PIL import Image
P=Path(__file__).resolve().parent;D=P.parent;R=1250.
E=D/'world-elevation-r01';C=D/'world-climate-r01';WAT=D/'world-watersheds-r01'
z=np.load(E/'elevation-candidate.npz');c=np.load(C/'climate-candidate.npz')
er=json.loads((E/'elevation-review.json').read_text());cr=json.loads((C/'climate-review.json').read_text())
assert hashlib.sha256(z['height_m'].tobytes()).hexdigest()==er['integer_grid_sha256']=='95440513468b98adff1e760bd03559bb6891e94e68645fde585afb4a484df131'
assert hashlib.sha256(np.asarray(c['temperature'],dtype='<f4').tobytes()).hexdigest()==cr['output_sha256']['seasonal_temperature']
H,W=c['ocean_fraction'].shape;assert (H,W)==(300,600);fac=5
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180;X,Y=np.meshgrid(lon,lat)
def block(a):return a.reshape(H,fac,W,fac)
ocean=z['oceanmask'];land=z['landmask'];depth=np.where(ocean,-z['height_m'].astype(np.int32),0)
coverage=block(ocean).mean(axis=(1,3));assert np.array_equal(coverage,c['ocean_fraction'])
min_d=block(depth).min(axis=(1,3));mean_d=block(depth).mean(axis=(1,3))
# Strict full-water coarse cells: no land bridges/false straits; unresolved coastal/mixed/polar cells remain unknown.
wet=(coverage==1)&(min_d>=20)&(np.abs(Y)<83)
# Unknown narrow corridors and polar most are deliberately not used as passages.
vertex=np.zeros((H+1,W),bool);vertex[1:H]=wet[:-1]&wet[1:]&np.roll(wet[:-1],1,1)&np.roll(wet[1:],1,1)
vy,vx=np.where(vertex);n=len(vy);vid=np.full((H+1,W),-1,np.int32);vid[vy,vx]=np.arange(n)
latv=np.degrees(np.arcsin(np.clip(1-2*np.arange(H+1)/H,-1,1)))
# Local metric and elliptic wind-driven streamfunction. Dimensioned coefficients are comparison settings.
# -laplacian psi - b d(psi)/dx = -curl, b>0 from Earthlike beta effect (not calibrated rotation dynamics).
dyN=R*np.abs(np.radians(latv[vy]-latv[vy-1]));dyS=R*np.abs(np.radians(latv[vy+1]-latv[vy]));dx=2*R*np.arcsin(np.cos(np.radians(latv[vy]))*np.sin(np.pi/W))
an=2/(dyN*(dyN+dyS));as_=2/(dyS*(dyN+dyS));aw=1/dx**2
beta=.022*np.cos(np.radians(latv[vy]));ae=aw+beta/dx
diag=an+as_+aw+ae
rr=[np.arange(n)];cc=[np.arange(n)];vv=[diag]
for yy,xx,a in [(vy-1,vx,an),(vy+1,vx,as_),(vy,(vx-1)%W,aw),(vy,(vx+1)%W,ae)]:
    j=vid[yy,xx];ok=j>=0;rr.append(np.flatnonzero(ok));cc.append(j[ok]);vv.append(-a[ok])
A=sparse.csc_matrix((np.concatenate(vv),(np.concatenate(rr),np.concatenate(cc))),shape=(n,n));solver=splu(A)
vertex_depth=(mean_d[:-1]+mean_d[1:]+np.roll(mean_d[:-1],1,1)+np.roll(mean_d[1:],1,1))/4
# Shallow shelf attenuation in forcing; no bathymetric hydraulic dynamics inferred.
depth_factor=.20+.80*np.clip(vertex_depth/600,0,1)
ew=2*R*np.arcsin(np.cos(np.radians(lat))*np.sin(np.pi/W));ns=R*np.abs(np.diff(np.radians(lat)))
def faces(psi):
    # East flux through west face; north flux through north face. Telescoping divergence.
    fx=psi[1:]-psi[:-1];fy=np.roll(psi,-1,1)-psi
    return fx,fy
uxmask=wet&np.roll(wet,1,1);uymask=np.zeros((H+1,W),bool);uymask[1:H]=wet[:-1]&wet[1:]
sol=[];mx=0
for j in range(4):
    u=c['wind_e'][j];v=c['wind_n'][j];speed=np.hypot(u,v);tx=u*speed;ty=v*speed
    dvdx=(np.roll(ty,-1,1)-np.roll(ty,1,1))/(2*ew[:,None])
    dudn=np.zeros_like(tx);dudn[1:-1]=(tx[:-2]-tx[2:])/(ns[:-1]+ns[1:])[:,None]
    cv=dvdx-dudn
    curl=(cv[:-1]+cv[1:]+np.roll(cv[:-1],1,1)+np.roll(cv[1:],1,1))/4
    rhs=-(curl*depth_factor)[vy-1,vx];q=solver.solve(rhs);rel=float(np.linalg.norm(A@q-rhs)/max(np.linalg.norm(rhs),1e-12));assert rel<1e-7
    psi=np.zeros((H+1,W));psi[vy,vx]=q
    fx,fy=faces(psi)
    assert np.max(np.abs(fx[~uxmask]))<1e-12 and np.max(np.abs(fy[~uymask]))<1e-12
    div=np.roll(fx,-1,1)-fx+fy[:-1]-fy[1:]
    assert np.max(np.abs(div))<1e-10
    # One scale across seasons; normalized transport fractions, not observed m/s.
    outgoing=np.maximum(np.roll(fx,-1,1),0)+np.maximum(-fx,0)+np.maximum(fy[:-1],0)+np.maximum(-fy[1:],0)
    mx=max(mx,float(outgoing.max()));sol.append({'psi':psi,'fx':fx,'fy':fy,'linear_residual':rel})
scale=.60/mx
for f in sol:
    f['fx']*=scale;f['fy']*=scale;f['psi']*=scale
    fx,fy=f['fx'],f['fy'];f['u']=(fx+np.roll(fx,-1,1))/2;f['v']=(fy[:-1]+fy[1:])/2
    f['net_div']=float(np.max(np.abs(np.roll(fx,-1,1)-fx+fy[:-1]-fy[1:])))
# Temperature reservoir control identical except current advection. Constant equal-area active mixed-layer proxy.
phi=np.radians(Y)
def sun(day):
    d=np.radians(23.4)*np.sin(2*np.pi*day/56);a=np.arccos(np.clip(-np.tan(phi)*np.tan(d),-1,1))
    return np.maximum(0,(a*np.sin(phi)*np.sin(d)+np.cos(phi)*np.cos(d)*np.sin(a))/np.pi)
qa=np.mean([sun(i) for i in range(56)],axis=0)
eq=[28-44*np.sin(phi)**2+48*(np.mean([sun(i-5) for i in np.arange(q-7,q+7)],axis=0)-qa) for q in [0,14,28,42]]
def step(T,fx,fy):
    # Signed upwind temperature transport. Each paired face loses/gains the same quantity.
    hx=fx*np.where(fx>=0,np.roll(T,1,1),T)
    hy=np.zeros((H+1,W));hy[1:H]=fy[1:H]*np.where(fy[1:H]>=0,T[1:],T[:-1])
    return T+hx-np.roll(hx,-1,1)-hy[:-1]+hy[1:]
T=eq[0].copy();T0=T.copy();ds=[];sst=[];base=[];heaterr=0.
for yr in range(3):
    for j,f in enumerate(sol):
        temp_acc=np.zeros_like(T);ctrl_acc=np.zeros_like(T0)
        for k in range(120):
            before=float(T[wet].sum());adv=step(T,f['fx'],f['fy']);err=abs(float(adv[wet].sum())-before);heaterr=max(heaterr,err)
            assert err<1e-8
            # Same restoring term for both; land and unresolved ocean are never advected.
            T[wet]=adv[wet]+.035*(eq[j][wet]-adv[wet]);T0[wet]+=.035*(eq[j][wet]-T0[wet])
            T[~wet]=eq[j][~wet];T0[~wet]=eq[j][~wet]
            if k>=60:temp_acc+=T/60;ctrl_acc+=T0/60
        if yr==2:
            d=temp_acc-ctrl_acc;d[~wet]=0;ds.append(d);sst.append(temp_acc);base.append(ctrl_acc)
delta=np.stack(ds); assert np.all(np.isfinite(delta))
# Atmospheric influence is a separate comparison coupling. Nearest valid sea anomaly attenuates over distance;
# it is not a solved coastal current, and never changes source coastline/topology.
def xyz(lo,la):
    lo,la=np.broadcast_arrays(np.radians(lo),np.radians(la));return np.stack([np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)],axis=-1)
Q=xyz(X,Y);wy,wx=np.where(wet);ch,i=cKDTree(Q[wy,wx]).query(Q.reshape(-1,3),workers=2);dist=(2*R*np.arcsin(np.clip(ch/2,0,1))).reshape(H,W);yi=wy[i].reshape(H,W);xi=wx[i].reshape(H,W)
ocean_adj=np.stack([d[yi,xi]*np.exp(-dist/65) for d in delta])
land_adj=.55*np.stack([d[yi,xi]*np.exp(-dist/110) for d in delta])
# Paired sensitivity calculation: exact same pinned model except explicit SST/nearby land proxy input.
# Do not modify or overwrite the original climate source/outputs.
script=(C/'build-climate.py').read_text()
marker="    tsea=28-44*np.sin(phi)**2+48*(io-annual)"
assert script.count(marker)==1
script=script.replace(marker,marker+"\n    tsea += ocean_adjustment[j]\n    tland += land_adjustment[j]")
assert "# Draw four seasonal panels" in script
script=script.split("# Draw four seasonal panels")[0]
np.savez_compressed(P/'ocean-current-candidate.npz',wet=wet,vertex=vertex,fx=np.stack([f['fx'] for f in sol]),fy=np.stack([f['fy'] for f in sol]),u=np.stack([f['u'] for f in sol]),v=np.stack([f['v'] for f in sol]),sst=np.stack(sst),sst_control=np.stack(base),sst_delta=delta,ocean_air_adjustment=ocean_adj,land_air_adjustment=land_adj)
# Save comparison outputs in this path; baseline remains immutable.
ns={'__file__':str(P/'climate-coupled.py'),'__name__':'__main__','ocean_adjustment':ocean_adj,'land_adjustment':land_adj}
exec(compile(script,'pinned-climate-coupling','exec'),ns)
cc=np.load(P/'climate-candidate.npz');ccr=json.loads((P/'climate-review.json').read_text())
dp=cc['precip'].sum(axis=0)-c['precip'].sum(axis=0)
g01=[{'candidate':a['candidate'],'before_mean_precip_mm':a['mean_precip_mm_model_year'],'after_mean_precip_mm':b['mean_precip_mm_model_year'],'before_runoff_mm':a['mean_runoff_potential_mm_model_year'],'after_runoff_mm':b['mean_runoff_potential_mm_model_year']} for a,b in zip(cr['G01_runoff_candidates'],ccr['G01_runoff_candidates'])]
def probe(lo,la):
    y=int(np.clip((1-math.sin(math.radians(la)))*H/2,0,H-1));x=int((lo+180)*W/360)%W
    return {'lon_lat':[lo,la],'resolved_ocean':bool(wet[y,x]),'nearest_resolved_km':float(dist[y,x]),'mean_sst_proxy_delta_C':float(ocean_adj[:,y,x].mean()),'annual_precip_delta_mm_model_year':float(dp[y,x])}
summary={'status':'closed wind-driven circulation design diagnostic, not calibrated current or SST; no deep currents, narrow passages, tidal/sea-ice/upwelling or circumpolar net circulation prediction','native_ocean_cells':int(ocean.sum()),'resolved_full_ocean_cells':int(wet.sum()),'resolved_native_equivalent_cells':int(wet.sum()*25),'resolved_percent_ocean':float(wet.sum()*25/ocean.sum()*100),'active_vertices':int(n),'four_seasons_linear_residual':[f['linear_residual'] for f in sol],'max_flux_divergence':max(f['net_div'] for f in sol),'land_face_flux_max':0,'paired_advective_heat_residual_max':heaterr,'sst_delta_min_max_C_by_season':[[float(d[wet].min()),float(d[wet].max())] for d in delta],'baseline_annual_land_precip':cr['annual_land_precip_mean_mm_model_year'],'coupled_annual_land_precip':ccr['annual_land_precip_mean_mm_model_year'],'baseline_annual_land_runoff':cr['annual_land_runoff_mean_mm_model_year'],'coupled_annual_land_runoff':ccr['annual_land_runoff_mean_mm_model_year'],'coupled_atmosphere_mass_error':ccr['atmosphere_mass_residual_max'],'coupled_land_mass_error':ccr['land_mass_residual_max'],'G01':g01,'probes':{k:probe(*p) for k,p in {'C1 eastern ocean':[145,35],'C4 east offshore':[-60,39],'C2 west offshore':[-17,48],'C3 west coast':[-13,9],'C6 east offshore':[114,-29]}.items()},'source_wind_hash':hashlib.sha256(c['wind_e'].tobytes()+c['wind_n'].tobytes()).hexdigest(),'result_hash':hashlib.sha256(np.stack([f['fx'] for f in sol]).tobytes()+np.stack([f['fy'] for f in sol]).tobytes()).hexdigest()}
(P/'ocean-review.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
# Reconstruct contour potentials from stored scaled face fluxes for identical review rendering.
for f in sol:
    f['psi']=np.vstack([np.zeros((1,W)),np.cumsum(f['fx'],axis=0)])
# Plot on the original R04 coastline; omitted ocean regions visibly gray. Arrows represent resolved face average.
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
fig=plt.figure(figsize=(15,9.4),facecolor='#f6f3ec')
fig.text(.045,.958,'LIVS  |  表層海流と気候比較 01',size=25,weight='bold',color='#183f4a')
fig.text(.045,.921,'候補の海域・水深・四季の風から循環を計算  •  海峡・沿岸の局所流・深層流・周極通過流はまだ対象外',size=12,color='#536b70')
ny,nx=540,1080;la2=90-(np.arange(ny)+.5)*180/ny;lo2=-180+(np.arange(nx)+.5)*360/nx
iy=np.clip(((1-np.sin(np.radians(la2)))*H/2).astype(int),0,H-1);jx=((lo2+180)*W/360).astype(int)
HH,WW=land.shape;iyf=np.clip(((1-np.sin(np.radians(la2)))*HH/2).astype(int),0,HH-1);jxf=((lo2+180)*WW/360).astype(int)
m=land[np.ix_(iyf,jxf)];om=ocean[np.ix_(iyf,jxf)];ww=wet[np.ix_(iy,jx)]
def mapbase(ax):
    ax.set_xlim(-180,180);ax.set_ylim(-90,90);ax.set_xticks([]);ax.set_yticks([]);ax.set_aspect('equal')
    rgb=np.full((ny,nx,3),[.88,.89,.88]);rgb[m]=[.91,.89,.81];rgb[ww&om]=[.82,.91,.94];rgb[~m&~om]=[.61,.75,.76]
    ax.imshow(rgb,extent=[-180,180,-90,90],interpolation='nearest')
    ax.contour(lo2,la2,m.astype(float),levels=[.5],colors='#455b62',linewidths=.3)
def vector_panel(pos,j,title):
    ax=fig.add_axes(pos);mapbase(ax)
    f=sol[j];psi=f['psi'][1:H]
    # Streamfunction contours provide paths without connecting across land.
    a=np.ma.masked_where(~vertex[1:H],psi);mx=float(np.max(np.abs(a)))
    lv=np.linspace(-mx,mx,24);ax.contour(lon-.3,latv[1:H],a,levels=lv,colors='#40849c',linewidths=.65,alpha=.82)
    px,py=np.meshgrid(np.arange(-174,180,12),np.arange(-74,76,9));ys=np.clip(((1-np.sin(np.radians(py)))*H/2).astype(int),0,H-1);xs=((px+180)*W/360).astype(int)%W
    ok=wet[ys,xs];u=f['u'][ys,xs];v=f['v'][ys,xs];mag=np.hypot(u,v);ok&=mag>0.004;ok&=ndimage.distance_transform_edt(wet)[ys,xs]>=2
    ax.quiver(px[ok],py[ok],u[ok],v[ok],color='#234f6b',scale=4.0,width=.0023,alpha=.95,zorder=5,minlength=.5)
    ax.set_title(title,fontsize=13,loc='left',weight='bold',color='#173f4a')
vector_panel([.045,.53,.44,.34],1,'北半球の夏｜表層循環候補')
vector_panel([.515,.53,.44,.34],3,'北半球の冬｜表層循環候補')
cmap=colors.LinearSegmentedColormap.from_list('diff',['#27528e','#7faad0','#f6f3e7','#e7a36a','#b84b35']);cmap.set_bad(alpha=0)
def diff_panel(pos,data,valid,lim,title,label):
    ax=fig.add_axes(pos);mapbase(ax)
    v=np.where(valid,data,np.nan)[np.ix_(iy,jx)];im=ax.imshow(np.ma.masked_invalid(v),extent=[-180,180,-90,90],cmap=cmap,norm=colors.Normalize(-lim,lim),interpolation='nearest')
    ax.contour(lo2,la2,m.astype(float),levels=[.5],colors='#455b62',linewidths=.25)
    ax.set_title(title,fontsize=13,loc='left',weight='bold',color='#173f4a')
    cb=fig.colorbar(im,ax=ax,orientation='horizontal',fraction=.043,pad=.04,extend='both');cb.ax.tick_params(labelsize=9);cb.set_label(label,fontsize=9)
diff_panel([.045,.115,.44,.34],delta.mean(axis=0),wet,.5,'表層水温：海流あり−なし（比較年平均）','°C  寒色：低下  暖色：上昇')
diff_panel([.515,.115,.44,.34],dp,c['land_fraction']>0,10,'降水：海流の熱影響を追加した場合','mm/比較年  寒色：減少  暖色：増加')
fig.text(.045,.035,'青線と矢印は解像できた海域内の診断循環。灰色は未解像水域。水温・降水の差は仮の輸送・熱応答条件による比較で実測値ではない。',fontsize=10,color='#536b70')
p=P/'LIVS-WORLD-OCEAN-01.png';fig.savefig(p,dpi=140,facecolor=fig.get_facecolor());plt.close(fig)
Image.open(p).convert('RGB').quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).save(p,optimize=True)
print(json.dumps(summary,ensure_ascii=False))

