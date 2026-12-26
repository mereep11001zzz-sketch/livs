#!/usr/bin/env python3
"""Publish compact verified core L fields and C compare; diagnose UAE/OMN excess without re-tuning."""
import numpy as np,json,hashlib,sys,shutil
from pathlib import Path
from scipy.spatial import cKDTree
from scipy import ndimage
root=Path('/tmp/livs-w108-root-src');cpath=Path('/tmp/livs-w109-climate');lpath=Path('/tmp/livs-w109-climate-L');out=Path(sys.argv[1]);out.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for n in ['C','L']: 
 p={'C':cpath,'L':lpath}[n];shutil.copy(p/'review.json',out/(n+'-review.json'))
shutil.copy(cpath/'build-global-climate.py',out/'build-global-climate.py')
C=np.load(cpath/'climate-candidate.npz');L=np.load(lpath/'climate-candidate.npz');O=np.load('/tmp/livs-w108-climate-src/climate-candidate.npz')
cr=json.loads((cpath/'review.json').read_text());lr=json.loads((lpath/'review.json').read_text())
assert sha(cpath/'climate-candidate.npz')==cr['output_sha256'] and sha(lpath/'climate-candidate.npz')==lr['output_sha256']
# Attribution diagnostic: exact computed fields, static coefficient not counterfactual rainfall.
Z=np.load(root/'elevation-candidate.npz');height=Z['height_m'].copy();isl=np.load(root/'island-patch.npz');a,b,c,d=isl['crop'];height[a:b,c:d]=isl['height_m'];p=np.load(root/'terrain-C-patch.npz');height[p['rows'],p['cols']]=p['height_m'];p=np.load('/tmp/livs-w109-terrain/L-from-C-height-patch.npz');height.ravel()[p['cell_id']]=p['height_m']
assert hashlib.sha256(height.tobytes()).hexdigest()==lr['native_height_sha256']
land=np.load(root/'combined-land-topology.npz')['landmask'];owner=np.load(root/'territorial-allocation-candidate.npz')['territorial_index_candidate'];frac=L['land_fraction'];of=L['ocean_fraction']
h=np.where(land,height,0).reshape(300,5,600,5).mean((1,3))/np.maximum(frac,1e-12)
lat=np.degrees(np.arcsin(1-2*(np.arange(300)+.5)/300));lon=(np.arange(600)+.5)*360/600-180;X,Y=np.meshgrid(lon,lat);R=1250
def xyz(lo,la):
 lo,la=np.broadcast_arrays(np.radians(lo),np.radians(la));return np.stack([np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)],axis=-1)
Q=xyz(X,Y);iy,ix=np.where(of>.05);dd=2*R*np.arcsin(np.minimum(cKDTree(Q[iy,ix]).query(Q.reshape(-1,3),workers=2)[0].reshape(300,600)/2,1))
u=L['wind_e'];v=L['wind_n'];oro=[];base=[];mono=[];uplifts=[]
def g(a,b,s):return np.exp(-.5*((a-b)/s)**2)
for j,center in enumerate([0,14,28,42]):
 itcz=9*np.sin(2*np.pi*center/56)+3*np.sin(np.radians(X*2))*frac;p=Y-itcz;ab=np.abs(p)
 wz=np.where(u[j]>=0,np.roll(h,1,1),np.roll(h,-1,1));nz=np.vstack([h[:1],h[:-1]]);sz=np.vstack([h[1:],h[-1:]]);vz=np.where(v[j]>=0,sz,nz)
 uplift=np.maximum(0,h-wz)*np.abs(u[j])+np.maximum(0,h-vz)*np.abs(v[j]);o=np.clip(uplift/18000,0,.13)*frac
 oro.append(o);base.append(.007+.026*g(p,0,12)+.020*g(ab,51,16));mono.append([.13,1.10,.29,-.95][j]*g(X,85,29)*g(Y,16,19));uplifts.append(uplift)
oro=np.stack(oro);base=np.stack(base);mono=np.stack(mono);uplifts=np.stack(uplifts)
compare={};profile={}
for name,code in [('ARE',260),('QAT',261),('KWT',262),('OMN',264),('PSX',255)]:
 sy,sx=np.where(owner==code);y,x=sy//5,sx//5;native_h=height[sy,sx];p=L['precip'][:,y,x];pold=O['precip'][:,y,x];pc=C['precip'][:,y,x]
 def groups(sel):
  if not sel.any():return None
  return {'cells':int(sel.sum()),'native_h_mean_m':float(native_h[sel].mean()),'mean_annual_precip_mm_model_year':float(p[:,sel].sum(0).mean()),'mean_season_precip_mm':p[:,sel].mean(1).tolist(),'mean_season_orographic_loss_term':oro[:,y[sel],x[sel]].mean(1).tolist(),'mean_coarse_distance_to_ocean_km':float(dd[y[sel],x[sel]].mean())}
 compare[name]={'cells':len(sy),'C_mean_precip_by_season':pc.mean(1).tolist(),'L_mean_precip_by_season':p.mean(1).tolist(),'old_frozen_W58_same_cells_precip':pold.mean(1).tolist(),'L_minus_C_mean_precip_mm_year':float((p-pc).sum(0).mean())}
 profile[name]={'cells':int(len(sy)),'mean_season_wind_e':u[:,y,x].mean(1).tolist(),'mean_season_wind_n':v[:,y,x].mean(1).tolist(),'mean_season_base_condensation_coefficient_before_clip':base[:,y,x].mean(1).tolist(),'mean_season_orographic_loss_addition_before_clip':oro[:,y,x].mean(1).tolist(),'mean_season_monsoon_v_forcing':(8.5*mono[:,y,x]).mean(1).tolist(),'mean_season_monsoon_u_forcing':(3.3*mono[:,y,x]).mean(1).tolist(),'season_uplift_index_mean':uplifts[:,y,x].mean(1).tolist(),'mean_distance_to_ocean_km':float(dd[y,x].mean()),'mean_land_fraction':float(frac[y,x].mean()),'groups':{'below_300m':groups(native_h<300),'300m_and_above':groups(native_h>=300)}}
diag={'status':'Static model coefficients and computed regional averages only. Cannot equate coefficient subtraction to rainfall counterfactual; conservative source tracing or controlled full atmosphere rerun needed.','C_to_L':compare,'L_forcing_profiles':profile,'old_17':lr['old_region_pass'],'C_17':cr['new_region_pass'],'L_17':lr['new_region_pass'],'C_5_contrasts':cr['new_contrast_pass'],'L_5_contrasts':lr['new_contrast_pass'],'global_L_minus_C_core':{}}
for k in ['temperature','precip','wind_e','wind_n','runoff_land_mm']:
 d=L[k]-C[k];diag['global_L_minus_C_core'][k]={'mean':float(d.mean()),'max_abs':float(np.abs(d).max()),'count_abs_gt_1e-9':int((np.abs(d)>1e-9).sum())}
(out/'regional-forcing-diagnostic.json').write_text(json.dumps(diag,ensure_ascii=False,indent=2)+'\n')
people={'ARE':'ラデーヴァ（UAE）','QAT':'カディーム（カタール）','KWT':'タルミール（クウェート）','OMN':'サーヴェル（オマーン）','PSX':'テルマリス（パレスチナ地域）'}
lines=['# WORLD109 全球大気・水収支比較（C/L）','','W108固定8b298edab8733e044cf81ce68df84f2ab5e67f0cから、地形Cおよび水系局地統合Lにそれぞれ対応するW54海洋循環/海温補正（別担当計算）を使い、W58 balancedの温度・風・降水・貯留を300×600の全球格子で各3モデル年×4季×128ステップ実際に再計算した。W55/56/57/58の選択済み変更を同一モデルに適用。W53温度・風とW54海洋は別担当で個別に再計算したが、W55/56/57の中間成果を全て別々に保存したわけではない。モデル年mmをゲーム内14日に換算しない。','','元W58の比較対象17領域・5対比を固定。Cは'+str(cr['new_region_pass'])+'/17・'+str(cr['new_contrast_pass'])+'/5、Lは'+str(lr['new_region_pass'])+'/17・'+str(lr['new_contrast_pass'])+'/5。大気質量残差最大 C '+str(cr['maximum_atmosphere_residual_mm_cell'])+' L '+str(lr['maximum_atmosphere_residual_mm_cell'])+'、陸残差最大 C '+str(cr['maximum_land_residual_mm_cell'])+' L '+str(lr['maximum_land_residual_mm_cell'])+' mm-cell。既存世界の設計判定であって新5国の気候採用ではない。','','|地理参考|C平均年降水|L平均年降水|L季節降水 春/夏/秋/冬|L季節温度°C 春/夏/秋/冬|','|---|---:|---:|---|---|']
lc={v['reference']:v for v in lr['new_countries']}
for k,row in compare.items():
 vals=lambda a:' / '.join(f'{x:.1f}'for x in a)
 lines.append('|'+ '|'.join([people[k],f"{sum(row['C_mean_precip_by_season']):.1f}",f"{sum(row['L_mean_precip_by_season']):.1f}",vals(row['L_mean_precip_by_season']),vals(lc[k]['mean_T_C'])])+'|')
lines+=['','## 新5国の未解決','UAEとオマーンの年降水が乾燥沿岸・山間と南の季節モンスーンという参考地理に対して全域的に過大な可能性。カタールも降水可否を比較する必要。旧17地点の合格だけでは新しい海岸・半島の湿度・水供給を証明しない。オマーン北部・UAEで風上の隆起／貯留／沿岸格子の混合の影響を明確に分ける。県や国の境界に降雨値を直接指定しない。局地気候の因果診断は regional-forcing-diagnostic.json にW58式の項、季節風、海までの距離、低地/高地の計算値を比較した。係数を抜けば降水が線形に減るという主張ではない。次回は海域由来の水蒸気トレーサ、山地の風上・風下、沿岸の降水係数、凝結・季節風の共通規則と気候領域を組み合わせて再検証する。','','実地参考（環境方向の根拠のみ）：[オマーン地理と季節風](https://www.fm.gov.om/en/about-oman/state/geography/)、[UAE概要](https://u.ae/en/about-the-uae/fact-sheet/)、[クウェート気候](https://e.gov.kw/sites/kgoenglish/Pages/Visitors/AboutKuwait/KuwaitAtaGlaneClimate.aspx)、[カタール概要](https://www.cra.gov.qa/en/ISRMM/About-Qatar)。現実の年降水を狙って値を挿入していない。','','## 固定資料と再現','- W53 build-climate.py blob 44215a2cfd2a1b6e909401fa3e3a3018c797a89a、W54 build-ocean.py fd48715aa49f77fbf0e48ad5edf2b2bc6ce0ace7、W55 calibrate-climate.py 9cd86955bc4ec410c3c28e37a7a9009817f7ca27、W56 run-cause.py 394159cd02ff2c45124cc6191edea933bf8c6b42、W57 plan-corridors.py 4d46dbca76c613a31aa4e090018e1a1a342eb162 / adjust-corridors.py 17ff77b07834358725e6d87e05e3b773b30a53c2、W58 test-fronts-balanced.py da1db6cc79c8cca9614b480a973ab4c8f3a9e603。固定コミットのdocs/design/world-*フォルダ。','- 独立再計算コード build-global-climate.py。呼出: python build-global-climate.py W58 W108_SOURCE OUTPUT W54_OCEAN_NPZ OLD_W58_NPZ [L_PATCH_NPZ]。選択済みW58式を明示して正確な順序で実行。W57海域の蒸発正値判定はO>.95かつW55式の蒸発下限が正のため常に成立し、同一経路条件に等価。原版ラッパのファイルI/Oは分離。W58式の古い配列そのものの完全一致を再証明したわけではない。','- C/L review.jsonのsource_hashesとnative height hash、全12質量台帳、旧/新17地域、5対比、5新国。保存はL作業全配列（21配列）のみ。上位 climate-chunk-manifest.json と split-materialize.py に従って .partNNN を再結合し容器SHAを照合する。C全配列は再計算用で重複を避け保存しない。地図・実行データ・気候正式採用なし。']
(out/'README.md').write_text('\n'.join(lines)+'\n')
print(json.dumps({'L17':lr['new_region_pass'],'L5':lr['new_contrast_pass'],'compare':compare,'ARE':profile['ARE'],'OMN':profile['OMN'],'C_L_deltas':diag['global_L_minus_C_core']},ensure_ascii=False),flush=True)

