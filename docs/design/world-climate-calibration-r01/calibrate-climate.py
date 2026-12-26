#!/usr/bin/env python3
"""One cross-continent calibration comparison; no preset regional precipitation or final biomes."""
from pathlib import Path
import json,math,hashlib
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager,colors
from PIL import Image
P=Path(__file__).resolve().parent;D=P.parent;R=1250.
C=D/'world-climate-r01';O=D/'world-ocean-r01';E=D/'world-elevation-r01'
# Fixed reference conditions set before running the candidate. They are coarse design screens,
# not formal Köppen categories (four seasonal rather than monthly means). Model-year depth not gameplay time.
# tmin/tmax in C; p and p_min in mm per comparison year/season. Contrast rules defined below.
targets=[
 ('C1-S','C1 南部季節雨平野',82,21,45,{'p':(700,2400),'warm':(20,40),'summer_winter_ratio':(2,1000)}),
 ('C1-P','C1 北側高原・雨陰',82,38,40,{'p':(0,600),'cold':(-65,0)}),
 ('C1-I','C1 東方温帯群島',131.4,34.5181,32,{'p':(600,2400),'warm':(15,32),'cold':(-10,15)}),
 ('C1-N','C1 北方森林',100,61,45,{'p':(200,1200),'warm':(10,25),'cold':(-55,0)}),
 ('C2-M','C2 中部河川平野',20.52,51.26,45,{'p':(450,1400),'warm':(12,30),'cold':(-20,10)}),
 ('C2-S','C2 南部温暖半島候補',22,38,32,{'p':(300,1400),'warm':(20,38),'cold':(-5,18)}),
 ('C3-T','C3 中央熱帯森林',7.8,6.51,55,{'p':(1200,4000),'p_min':(120,1500),'cold':(18,40)}),
 ('C3-D','C3 北部乾燥域',8,24,50,{'p':(0,350),'warm':(20,45)}),
 ('C3-S','C3 南方草原',20,-24,45,{'p':(300,1200),'warm':(18,38)}),
 ('C4-P','C4 中央大平原',-100,43,60,{'p':(300,1200),'warm':(15,35),'cold':(-30,8)}),
 ('C4-W','C4 西側高山',-118,49,45,{'cold':(-50,0),'warm':(-10,24)}),
 ('C5-T','C5 熱帯大流域森林',-56.64,-10.99,55,{'p':(1200,4000),'p_min':(120,1500),'cold':(18,40)}),
 ('C5-S','C5 南部草原',-63,-38,45,{'p':(250,1000),'warm':(12,30)}),
 ('C6-D','C6 内陸乾燥盆地',82,-27,45,{'p':(0,350),'warm':(18,40)}),
 ('C6-E','C6 東岸生活圏候補',102,-26,35,{'p':(500,1800),'warm':(18,38)}),
 ('C7-I','C7 氷床内陸候補',-6,-85.815,40,{'warm':(-60,0),'p':(10,400)}),
 ('C7-C','C7 沿岸露岩候補',60,-63,30,{'warm':(-10,12),'p':(20,800)})]
contrasts=[('G01 southern plain wetter than plateau','C1-S','C1-P','p',2.),('C3 tropical wetter than dry north','C3-T','C3-D','p',3.),('C6 east wetter than inland','C6-E','C6-D','p',1.5),('C7 coast warmer than interior','C7-C','C7-I','warm_difference',5.),('C4 range colder than plains','C4-P','C4-W','warm_difference',3.)]
# Preserve raw and coupled reference. Reuse its actual SST/coastal-air increments.
b=np.load(O/'climate-candidate.npz');oc=np.load(O/'ocean-current-candidate.npz')
orr=json.loads((O/'ocean-review.json').read_text());cr=json.loads((O/'climate-review.json').read_text())
h=np.load(E/'elevation-candidate.npz');L=b['land_fraction'];H,W=L.shape;assert (H,W)==(300,600)
assert hashlib.sha256(h['height_m'].tobytes()).hexdigest()==cr['elevation_grid_hash']
assert hashlib.sha256(oc['fx'].tobytes()+oc['fy'].tobytes()).hexdigest()==orr['result_hash']
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180;X,Y=np.meshgrid(lon,lat)
def xyz(x,y):
    x,y=np.broadcast_arrays(np.radians(x),np.radians(y));return np.stack([np.cos(y)*np.cos(x),np.cos(y)*np.sin(x),np.sin(y)],axis=-1)
Q=xyz(X,Y)
def sample(T,Pp,veg=None):
    result=[]
    for id,name,lo,la,radius,spec in targets:
        d=2*R*np.arcsin(np.clip(np.linalg.norm(Q-xyz(lo,la),axis=-1)/2,0,1));sel=(d<=radius)&(L>=.5);assert sel.sum()>0,id
        def avg(a):return float(np.average(a[sel],weights=L[sel]))
        ts=[avg(a) for a in T];ps=[avg(a) for a in Pp]
        values={'p':sum(ps),'p_min':min(ps),'warm':max(ts),'cold':min(ts),'summer_winter_ratio':ps[1]/max(ps[3],.1)}
        checks={k:bool(a<=values[k]<=b) for k,(a,b) in spec.items()}
        result.append({'id':id,'name':name,'lon_lat':[lo,la],'radius_km':radius,'cells':int(sel.sum()),'weighted_land_area_km2':float(L[sel].sum()*4*math.pi*R**2/(H*W)),'criteria':spec,'values':values,'T_seasons_C':ts,'P_seasons_mm':ps,'checks':checks,'pass':all(checks.values()),'green_proxy':avg(veg) if veg is not None else None})
    by={a['id']:a for a in result};comp=[]
    for name,a,b,k,value in contrasts:
        q=by[a]['values'];z=by[b]['values'];v=q['p']/max(z['p'],.1) if k=='p' else q['warm']-z['warm'];comp.append({'name':name,'threshold':value,'actual':v,'pass':bool(v>=value)})
    return result,comp
baseline,basecontrast=sample(b['temperature'],b['precip'])
# Common water rules only; no regional precipitation target is injected into the model.
s=(C/'build-climate.py').read_text()
def replace(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
replace("    tsea=28-44*np.sin(phi)**2+48*(io-annual)","    tsea=28-44*np.sin(phi)**2+48*(io-annual)\n    tsea += ocean_adjustment[j]\n    tland += land_adjustment[j]")
# Mixing acts through paired conservative face exchange, no new water. Longer vapor transport
# relative to precipitation and conditional (soil-moisture and temperature) transpiration.
replace("    loss=np.clip(.009+.032*g(p,0,12)+.023*g(ab,51,16)+oro*L,.007,.18)","    loss=np.clip(.007+.026*g(p,0,12)+.020*g(ab,51,16)+oro*L,.006,.18)")
replace("    flows*=np.minimum(.82/np.maximum(flows.sum(axis=0),1e-9),3.5)","    flows*=np.minimum(.78/np.maximum(flows.sum(axis=0),1e-9),3.5)\n    flows+=.035\n    flows[2,0]=0;flows[3,-1]=0")
replace("vapor=np.zeros_like(L);soil=15*L;snow=np.zeros_like(L);results=[]","vapor=np.zeros_like(L);soil=15*L;snow=np.zeros_like(L);vegetation=np.where(L>0,.15,0.);results=[]")
replace("eo=O*np.clip(.65+.12*np.maximum(F['tsea'],0),.15,4.2)","eo=1.25*O*np.clip(.65+.12*np.maximum(F['tsea'],0),.15,4.2)")
replace("el=np.minimum(soil,L*np.clip(.10+.028*np.maximum(F['tland'],0),.08,1.5))","thermal=np.clip((F['tland']+3)/22,0,1)\n            moist=np.clip(soil/np.maximum(25*L,1e-12),0,1)\n            vegetation += .025*(thermal*moist*(L>0)-vegetation)\n            el=np.minimum(soil,L*np.clip(.10+.038*np.maximum(F['tland'],0)+.65*vegetation,.08,2.2))")
replace("vapor=transfer(vapor,F['flows'])","vapor=transfer(transfer(vapor,F['flows']),F['flows'])")
replace("precip=vapor*F['loss'];vapor-=precip","effective_loss=np.minimum(F['loss']+.016*L*vegetation*thermal,.24)\n            precip=vapor*effective_loss;vapor-=precip")
replace("cap=55*L;run=np.maximum(soil-cap,0)+np.minimum(soil,cap)*.006","cap=(55+80*vegetation)*L;run=np.maximum(soil-cap,0)+np.minimum(soil,cap)*.004")
# The basin sum uses many floating-point additions; compare at its actual scale and log the error.
replace("assert abs(discharge.sum()-run_native[land].sum()*area)<1e-5","routing_sum_error=abs(float(discharge.sum()-run_native[land].sum()*area)); routing_sum_total=float(run_native[land].sum()*area); assert routing_sum_error<=max(1e-5,routing_sum_total*1e-12)")
assert "# Draw four seasonal panels" in s
s=s.split("# Draw four seasonal panels")[0]
ns={'__file__':str(P/'climate-calibrated.py'),'__name__':'__main__','ocean_adjustment':oc['ocean_air_adjustment'],'land_adjustment':oc['land_air_adjustment']}
exec(compile(s,'candidate-hydroclimate-calibration','exec'),ns)
candidate=np.load(P/'climate-candidate.npz');trend=ns['vegetation']
assert np.array_equal(candidate['land_fraction'],b['land_fraction']) and np.array_equal(candidate['ocean_fraction'],b['ocean_fraction'])
assert np.allclose(candidate['temperature'],b['temperature'])
after,aftercontrast=sample(candidate['temperature'],candidate['precip'],trend)
review={'status':'regional design screens for calibration, not adopted biome limits or physical validation; same thermal inputs, water rules changed','targets_predeclared':True,'baseline':baseline,'candidate':after,'baseline_contrasts':basecontrast,'candidate_contrasts':aftercontrast,'count_baseline':sum(a['pass'] for a in baseline),'count_candidate':sum(a['pass'] for a in after),'contrast_pass_baseline':sum(a['pass'] for a in basecontrast),'contrast_pass_candidate':sum(a['pass'] for a in aftercontrast),'same_thermal_inputs':True,'routing_sum_error_mm_km2':ns['routing_sum_error'],'routing_sum_total_mm_km2':ns['routing_sum_total'],'source_ocean_sha256':orr['result_hash'],'changes':['conservative mixing + 2 transport passes','land soil moisture/temperature-driven vegetation proxy','water-limited evapotranspiration, dynamic soil water capacity','common ocean evaporation multiplier and longer moisture residence'],'green_index_hash':hashlib.sha256(np.asarray(trend,dtype='<f4').tobytes()).hexdigest()}
(P/'calibration-review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n')
# Preserve explicit green proxy and a schematic ecosystem potential classification. No species or actual vegetation.
tp=candidate['temperature'];pp=candidate['precip'];pa=pp.sum(0);pmn=pp.min(0);ti=tp.min(0);ta=tp.max(0)
cat=np.full(L.shape,0,np.int8);landmask=L>0
cat[landmask]=1 # dry/low rainfall
cat[landmask&(pa>=350)]=2 # seasonal steppe/grass
cat[landmask&(ta>10)&(ti>=-5)&(pa>=500)]=3 # temperate forest potential
cat[landmask&(ta>10)&(ti<-5)&(pa>=200)]=4 # cold forest potential
cat[landmask&(ti>=18)&(pa>=500)]=5 # tropical seasonal vegetation
cat[landmask&(ti>=18)&(pa>=1200)&(pmn>=120)]=6 # tropical humid potential
cat[landmask&(ta<10)]=7;cat[landmask&(ta<=0)]=8
np.savez_compressed(P/'ecosystem-potential.npz',category=cat,green_proxy=trend)
# Review visual: compare baseline/candidate map with region outcomes and potential biomes, not a finalized map.
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
fig=plt.figure(figsize=(16,11.5),facecolor='#f6f3ec')
fig.text(.04,.964,'LIVS  |  大陸の気候・生態条件の比較 01',size=24,weight='bold',color='#183f4a')
fig.text(.04,.93,'同じ地形・海流・気温を保持して水分循環だけ比較  •  色は生態の成立可能性（実際の植生ではない）',size=12,color='#526d73')
ny,nx=450,900;la2=90-(np.arange(ny)+.5)*180/ny;lo2=-180+(np.arange(nx)+.5)*360/nx
iy=np.clip(((1-np.sin(np.radians(la2)))*H/2).astype(int),0,H-1);jx=((lo2+180)*W/360).astype(int)
iyf=np.clip(((1-np.sin(np.radians(la2)))*1500/2).astype(int),0,1499);jxf=((lo2+180)*3000/360).astype(int);lm=h['landmask'][np.ix_(iyf,jxf)]
Pc=colors.LinearSegmentedColormap.from_list('precip',['#ead3a4','#f4edcf','#a9d2ad','#65b49d','#3c83a7','#2d496c'])
def precip_panel(pos,a,title):
    ax=fig.add_axes(pos);dat=a[np.ix_(iy,jx)];dat=np.where(lm,dat,np.nan)
    ax.set_facecolor('#d7e6e9');im=ax.imshow(dat,extent=[-180,180,-90,90],cmap=Pc,norm=colors.Normalize(0,1800),interpolation='nearest',aspect='equal')
    ax.set_xticks([]);ax.set_yticks([]);ax.set_title(title,fontsize=13,loc='left',weight='bold',color='#173f4a')
    cb=fig.colorbar(im,ax=ax,orientation='horizontal',fraction=.037,pad=.025,extend='max');cb.ax.tick_params(labelsize=8);cb.set_label('mm/比較年',fontsize=9)
precip_panel([.04,.666,.44,.22],b['precip'].sum(0),'以前｜海流連動後の降水')
precip_panel([.52,.666,.44,.22],pa,'今回｜水分循環を調整した降水')
ax=fig.add_axes([.04,.36,.56,.242]);cm=colors.ListedColormap(['#d7e6e9','#e3c58e','#d6d58c','#77ae8e','#628e82','#b4c95e','#337859','#b2c9d2','#e7ecee'])
pd=np.where(lm,cat[np.ix_(iy,jx)],0);ax.imshow(pd,extent=[-180,180,-90,90],cmap=cm,norm=colors.BoundaryNorm(np.arange(-.5,9.5),9),interpolation='nearest',aspect='equal');ax.set_xticks([]);ax.set_yticks([]);ax.set_title('気候だけから見た生態ポテンシャル（候補）',loc='left',fontsize=13,weight='bold',color='#173f4a')
for a in after:
    x,y=a['lon_lat'];ax.scatter(x,y,s=14,color='#1f6b49' if a['pass'] else '#a94434',edgecolor='white',linewidth=.35,zorder=6)
from matplotlib.patches import Patch
fig.legend(handles=[Patch(fc=cm(i),label=label) for i,label in enumerate(['乾燥域','草原・季節乾燥','温帯森林候補','冷温帯森林候補','熱帯季節植生','熱帯湿潤植生','寒冷・ツンドラ','氷雪気候候補'],start=1)],loc='lower left',bbox_to_anchor=(.04,.29),ncol=4,frameon=False,fontsize=9)
fig.text(.64,.59,'地域の比較条件',fontsize=15,weight='bold',color='#173f4a')
fig.text(.64,.55,f"前  {review['count_baseline']}/17  →  今回  {review['count_candidate']}/17",fontsize=16,weight='bold',color='#345f64')
fig.text(.64,.51,'地域間の差の比較',fontsize=11,color='#526d73')
fig.text(.64,.477,f"前  {review['contrast_pass_baseline']}/5  →  今回  {review['contrast_pass_candidate']}/5",fontsize=14,weight='bold',color='#345f64')
fig.text(.64,.435,'緑点＝設定した比較条件成立',fontsize=10,color='#346d54')
fig.text(.64,.404,'赤点＝まだ不足。正式な気候分類ではない',fontsize=10,color='#a94434')
# Compact all-region diagnostic table, one review figure (no redundant charts).
tx=fig.add_axes([.04,.045,.92,.225]);tx.axis('off')
for j,rows in enumerate([after[:9],after[9:]]):
    lx=.005+j*.5
    tx.text(lx,1.02,'地域比較',fontsize=11,weight='bold',color='#173f4a');tx.text(lx+.255,1.02,'降水 前→今回',fontsize=10,weight='bold');tx.text(lx+.415,1.02,'条件',fontsize=10,weight='bold')
    for i,a in enumerate(rows):
        y=.9-i*.103;before=next(b for b in baseline if b['id']==a['id'])
        tx.text(lx,y,a['name'],fontsize=9,color='#293b41')
        tx.text(lx+.255,y,f"{before['values']['p']:.0f} → {a['values']['p']:.0f}",fontsize=9,color='#293b41')
        tx.text(lx+.415,y,'成立' if a['pass'] else '不足',fontsize=9,weight='bold',color='#23724f' if a['pass'] else '#a94434')
fig.text(.04,.012,'降水量は比較年。氷床・土壌地質・具体的な種・植生分布・地域の正式採用は未確定。',fontsize=10,color='#526d73')
p=P/'LIVS-WORLD-CLIMATE-CALIBRATION-01.png';fig.savefig(p,dpi=140,facecolor=fig.get_facecolor());plt.close(fig)
Image.open(p).convert('RGB').quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).save(p,optimize=True)
print(json.dumps({'pass_before':review['count_baseline'],'pass_after':review['count_candidate'],'contrasts_before':review['contrast_pass_baseline'],'contrasts_after':review['contrast_pass_candidate'],'regions':[{'id':a['id'],'before':b['values']['p'],'after':a['values']['p'],'checks':a['checks']} for a,b in zip(after,baseline)]},ensure_ascii=False))

