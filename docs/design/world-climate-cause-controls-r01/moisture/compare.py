#!/usr/bin/env python3
"""W110 matched marine sensitivity and conservative passive vapor tracing."""
import argparse,json,hashlib,csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager,colors
p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--src',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
s=a.src;w=a.work;o=a.out;o.mkdir(exist_ok=True,parents=True)
def sha(x):return hashlib.sha256(x).hexdigest()
def read(p):return json.loads(p.read_text())
def write(p,v):p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
base=np.load(a.base);baseR=read(s/'L-review.json');tag=np.load(w/'trace-baseline'/'climate-candidate.npz');tagp=np.load(w/'trace-baseline'/'marine-source-tag.npz')['marine_precip'];tr=read(w/'trace-baseline'/'marine-tag-review.json')
assert set(base.files)==set(tag.files)
checks=[]; ck=lambda k,v:checks.append({'check':k,'pass':bool(v)})
for k in base.files:ck('tag baseline array bitwise matched '+k,np.array_equal(tag[k],base[k]))
ck('12 passive tracer balance residual all <1e-6',len(tr)==12 and max(abs(x['marine_residual_mm_cell']) for x in tr)<1e-6)
ck('passive tag precipitation bounded',np.all(tagp>=-1e-9) and np.all(tagp<=base['precip']+1e-8))
ck('tag storage nonnegative',min(min(x['minimum_marine_vapor'],x['minimum_other_vapor']) for x in tr)>=-1e-9)
own=np.load(s/'territorial-allocation-candidate.npz')['territorial_index_candidate']
z=np.load(s/'elevation-candidate.npz');oldL=z['landmask'].copy();oldO=z['oceanmask'].copy();patch=np.load(s/'island-patch.npz');r0,r1,c0,c1=patch['crop'];oldL[r0:r1,c0:c1]=patch['landmask'];oldO[r0:r1,c0:c1]=patch['oceanmask']
agg=lambda v:v.reshape(300,5,600,5).mean((1,3),dtype='f8')
oldLc=agg(oldL);oldOc=agg(oldO);newLc=base['land_fraction'];newOc=base['ocean_fraction'];restored=~oldL & (own>0)
# Native new region cells use same coarse-cell atmospheric precip. No fine climate inference.
regions=[('ARE',260),('QAT',261),('KWT',262),('OMN',264),('PSX',255)]
reg={}
for name,code in regions:
 yy,xx=np.where(own==code);assert len(yy)>0 and (~oldL[yy,xx]).all()
 cy,cx=yy//5,xx//5;bp=base['precip'][:,cy,cx];tp=tagp[:,cy,cx];ev=base['ocean_E'][:,cy,cx]
 reg[name]={'cells':int(len(yy)),'coarse_cells':int(np.unique(cy*600+cx).size),'old_mean_ocean_fraction':float(oldOc[cy,cx].mean()),'new_mean_ocean_fraction':float(newOc[cy,cx].mean()),'old_mean_land_fraction':float(oldLc[cy,cx].mean()),'new_mean_land_fraction':float(newLc[cy,cx].mean()),'base_annual_precip_mm_model_year':float(bp.sum(0).mean()),'marine_last_source_precip_fraction':float(tp.sum()/bp.sum()),'marine_last_source_precip_fraction_season':[float(t.sum()/p.sum()) for t,p in zip(tp,bp)],'mean_coarse_ocean_evap_mm_model_year_cell':float(ev.sum(0).mean()),'native_in_now_all_land_coarse_cells':int((newLc[cy,cx]==1).sum()),'marine_last_source_fraction_now_all_land_coarse_cells':float(tp[:,newLc[cy,cx]==1].sum()/bp[:,newLc[cy,cx]==1].sum()) if (newLc[cy,cx]==1).any() else None}
for k,v in reg.items():ck(k+' finite and bounded marine fraction',0<=v['marine_last_source_precip_fraction']<=1)
global_summary={'baseline_precip_mm_cell':float(base['precip'].sum()),'baseline_ocean_evap_mm_cell':float(base['ocean_E'].sum()),'baseline_land_evap_mm_cell':float(base['land_E'].sum()),'global_last_marine_precip_fraction':float(tagp.sum()/base['precip'].sum()),'land_last_marine_precip_fraction_weighted':float((tagp*newLc).sum()/base['land_P'].sum()),'ocean_last_marine_precip_fraction_weighted':float((tagp*newOc).sum()/base['ocean_P'].sum())}
runs={};rain={}
for f in [.5,.75]:
 d=w/('scale-'+str(f)[1:]);res=np.load(d/'climate-candidate.npz');rr=read(d/'review.json')
 # With matching thermal/wind state this scales only the ocean input; downstream dynamics respond.
 for k in ['temperature','land_temperature','sea_temperature','wind_e','wind_n','land_fraction','ocean_fraction','inland_fraction']:ck(str(f)+' fixed '+k,np.array_equal(res[k],base[k]))
 ck(str(f)+' ocean evaporation exactly scaled within accumulation rounding',np.allclose(res['ocean_E'],f*base['ocean_E'],rtol=1e-13,atol=1e-11))
 ck(str(f)+' complete conserved mass ledger',len(rr['mass_checks'])==12 and max(abs(rr[k]) for k in ['maximum_atmosphere_residual_mm_cell','maximum_land_residual_mm_cell','maximum_precip_partition_residual_mm_cell'])<1e-6 and min(x['min_storage'] for x in rr['mass_checks'])>=-1e-9)
 old={x['id']:x for x in baseR['new_regions']};new={x['id']:x for x in rr['new_regions']}
 rows=[]
 for k,v in new.items():
  rows.append({'id':k,'name':v['name'],'baseline_passed':old[k]['passed'],'test_passed':v['passed'],'base_p':old[k]['values']['p'],'test_p':v['values']['p'],'delta_p':v['values']['p']-old[k]['values']['p'],'failed_checks':[k for k,b in v['checks'].items() if not b],'checks':v['checks']})
 ctr0={v['name']:v for v in baseR['new_contrasts']};ct=[]
 for v in rr['new_contrasts']:ct.append({'name':v['name'],'base_actual':ctr0[v['name']]['actual'],'new_actual':v['actual'],'threshold':v['threshold'],'base_passed':ctr0[v['name']]['passed'],'new_passed':v['passed']})
 newregions={}
 for name,code in regions:
  yy,xx=np.where(own==code);cy=yy//5;cx=xx//5;bp=reg[name]['base_annual_precip_mm_model_year'];v=float(res['precip'][:,cy,cx].sum(0).mean());newregions[name]={'precip_mm_model_year':v,'delta_mm':v-bp,'ratio':v/bp,'mean_runoff_mm_model_year':float(res['runoff_land_mm'][cy,cx].mean())}
 runs[str(f)]={'factor':f,'old17_pass':rr['new_region_pass'],'old5_contrast_pass':rr['new_contrast_pass'],'old17':rows,'old5_contrasts':ct,'new_regions':newregions,'annual_global_precip_mm_cell':float(res['precip'].sum()),'annual_ocean_E_mm_cell':float(res['ocean_E'].sum()),'annual_land_E_mm_cell':float(res['land_E'].sum()),'annual_land_P_mm_cell':float(res['land_P'].sum()),'global_land_mean_precip_mm_model_year':float(res['land_P'].sum()/newLc.sum()),'mass_checks':rr['mass_checks'],'source_output_sha256':sha((d/'climate-candidate.npz').read_bytes())}
 rain[str(f)]=res['precip'].sum(0)
assert all(v['pass'] for v in checks),[x for x in checks if not x['pass']]
report={'status':'controlled sensitivity only, not adopted correction; fixed L topography/W54 fields, only marine evaporation multiplier modified; tracer attributes last evaporation source in model, not actual hydrological origins','source_fixed_commit':'aa8ecba2129afb25c3882a1d97a33017a1e7f6af','source_baseline_sha256':sha(a.base.read_bytes()),'checks':checks,'check_count':len(checks),'passed':True,'baseline_W109_gate':{'regions':baseR['new_region_pass'],'contrasts':baseR['new_contrast_pass']},'baseline_global':global_summary,'baseline_regions':reg,'marine_trace_12_ledgers':tr,'runs':runs}
write(o/'report.json',report)
rws=[]
for k,v in reg.items():rws.append({'reference':k,'W109_annual_precip':v['base_annual_precip_mm_model_year'],'last_marine_pct':100*v['marine_last_source_precip_fraction'],'old_coarse_ocean_pct':100*v['old_mean_ocean_fraction'],'new_coarse_ocean_pct':100*v['new_mean_ocean_fraction'],'marine_half_precip':runs['0.5']['new_regions'][k]['precip_mm_model_year'],'marine_75pct_precip':runs['0.75']['new_regions'][k]['precip_mm_model_year']})
with (o/'region-comparison.csv').open('w',encoding='utf-8-sig',newline='') as f:
 q=csv.DictWriter(f,fieldnames=list(rws[0]));q.writeheader();q.writerows(rws)
# Simple exact native topology rendering / coarse projection.
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
top=np.load(s/'combined-land-topology.npz');lm=top['landmask'];H,W=300,600;lat=90-(np.arange(540)+.5)*180/540;lon=-180+(np.arange(1080)+.5)*360/1080
iy=np.clip(((1-np.sin(np.radians(lat)))*H/2).astype(int),0,H-1);ix=((lon+180)*W/360).astype(int);yy=np.clip(((1-np.sin(np.radians(lat)))*1500/2).astype(int),0,1499);xx=((lon+180)*3000/360).astype(int)
land=lm[np.ix_(yy,xx)];bp=base['precip'].sum(0);marine=np.divide(tagp.sum(0),bp,out=np.zeros_like(bp),where=bp>0)
fig,axs=plt.subplots(2,2,figsize=(15,8.8),facecolor='#f6f3ec');fig.subplots_adjust(left=.035,right=.98,bottom=.115,top=.83,hspace=.23,wspace=.1)
fig.suptitle('LIVS WORLD110  |  海洋蒸発の感度比較',x=.035,y=.96,ha='left',fontsize=25,fontweight='bold',color='#173f4a')
fig.text(.035,.9,'地形・海流・風・気温は固定。降水中の最後の蒸発源を追跡し、海洋蒸発量だけを変えた比較。',fontsize=12,color='#365867')
def panel(ax,z,title,cmap,vmin,vmax,lab):
 x=np.where(newLc>=.05,z,np.nan);im=ax.imshow(x[np.ix_(iy,ix)],extent=[-180,180,-90,90],cmap=cmap,vmin=vmin,vmax=vmax,interpolation='nearest');ax.contour(lon,lat,land.astype(float),levels=[.5],colors='#334c56',linewidths=.3);ax.set_xticks([]);ax.set_yticks([]);ax.set_title(title,loc='left',fontsize=13,color='#173f4a');fig.colorbar(im,ax=ax,orientation='horizontal',fraction=.046,pad=.04,extend='max').set_label(lab)
panel(axs[0,0],bp,'W109 L 原基準｜年間降水','viridis',0,2200,'mm/比較年')
panel(axs[0,1],marine,'原基準｜直近の蒸発源が海洋である割合','Blues',0,1,'0＝陸 / 1＝海')
panel(axs[1,0],bp-rain['0.75'],'海洋蒸発75%｜降水減少量','YlOrBr',0,1000,'mm/比較年')
panel(axs[1,1],bp-rain['0.5'],'海洋蒸発50%｜降水減少量','YlOrBr',0,1000,'mm/比較年')
fig.text(.035,.015,'モデルの感度比較。地域固有補正なし。水分の実起源、実測気候、年間の世界暦換算、供給量を意味しない。',fontsize=11,color='#365867')
fig.savefig(o/'LIVS-WORLD110-marine-sensitivity.png',dpi=120,facecolor=fig.get_facecolor());plt.close(fig)
print('PASS',len(checks),global_summary,[(k,v['old17_pass'],v['old5_contrast_pass']) for k,v in runs.items()],rws)
