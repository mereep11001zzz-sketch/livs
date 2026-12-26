#!/usr/bin/env python3
"""Review independent World56 sensitivities; validate existing arrays and all region tests."""
import json,sys,math,hashlib
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager,colors
from matplotlib.patches import Patch,Rectangle
from PIL import Image
P=Path(__file__).resolve().parent;D=P.parent;ref=D/'world-climate-calibration-r01'
r0=json.loads((ref/'calibration-review.json').read_text());baseline=r0['candidate'];b=np.load(ref/'climate-candidate.npz');L=b['land_fraction'];H,W=L.shape
lat=np.arcsin(1-2*(np.arange(H)+.5)/H);lon=np.radians((np.arange(W)+.5)*360/W-180)
labels={'temperature':'気温応答','precip':'水分輸送','snow':'極域雪供給','temperature-precip':'気温＋水分','temperature-snow':'気温＋極域','precip-snow':'水分＋極域','temperature-precip-snow':'3要因統合','temperature-snowmix':'気温＋極域交換','temperature-precipmix':'気温＋中緯度交換'}
modes=sys.argv[1:] or ['temperature','precip','snow']
trials=[];br={a['id']:a for a in baseline}
for mode in modes:
    root=P/mode;review=json.loads((root/'calibration-review.json').read_text());c=np.load(root/'climate-candidate.npz');clim=json.loads((root/'climate-review.json').read_text())
    assert np.array_equal(c['land_fraction'],b['land_fraction']) and np.array_equal(c['ocean_fraction'],b['ocean_fraction'])
    assert np.allclose(c['temperature'],b['temperature']) == ('temperature' not in mode)
    for row in review['candidate']:
        old=br[row['id']];assert old['criteria']==row['criteria']
        lo,la=np.radians(row['lon_lat']);dot=np.sin(lat[:,None])*math.sin(la)+np.cos(lat[:,None])*math.cos(la)*np.cos(lon[None,:]-lo)
        sel=(1250*np.arccos(np.clip(dot,-1,1))<=row['radius_km'])&(L>=.5)
        t=[float(np.average(x[sel],weights=L[sel])) for x in c['temperature']];p=[float(np.average(x[sel],weights=L[sel])) for x in c['precip']]
        assert np.allclose(t,row['T_seasons_C']) and np.allclose(p,row['P_seasons_mm'])
        q={'p':sum(p),'p_min':min(p),'warm':max(t),'cold':min(t),'summer_winter_ratio':p[1]/max(p[3],.1)}
        checks={k:bool(lo<=q[k]<=hi) for k,(lo,hi) in row['criteria'].items()};assert checks==row['checks']
    for f in clim['seasonal_ledger_mm_cell']:
        s=f['water_sums'];assert abs(s['ocean_E']+s['land_E']-s['P']-f['at_change'])<1e-6
        assert abs(s['land_P']-s['land_E']-s['runoff']-f['land_storage_change'])<1e-6
    after={a['id']:a for a in review['candidate']};reg=[k for k in br if br[k]['pass'] and not after[k]['pass']];new=[k for k in br if not br[k]['pass'] and after[k]['pass']]
    assert reg==review['regressed'] and new==review['newly_passing']
    parent=next((x for x in trials if x['mode']=='temperature'),None) if mode.startswith('temperature-') else None
    parent_reg=[a['id'] for a in parent['regions'] if a['pass'] and not after[a['id']]['pass']] if parent else []
    parent_new=[a['id'] for a in parent['regions'] if not a['pass'] and after[a['id']]['pass']] if parent else new
    viable=not reg and not parent_reg and not review['contrast_regressed'] and review['count_candidate']>r0['count_candidate'] and (not parent or review['count_candidate']>parent['pass_count'])
    trials.append({'mode':mode,'name':labels.get(mode,mode),'pass_count':review['count_candidate'],'new_pass':new,'regress':reg,'parent_regress':parent_reg,'parent_new':parent_new,'contrast_count':review['contrast_pass_candidate'],'contrast_regress':review['contrast_regressed'],'viable_next_candidate':bool(viable),'regions':review['candidate'],'climate_ledger':clim['seasonal_ledger_mm_cell'],'routing_sum_error':review['routing_sum_error_mm_km2'],'routing_sum_total':review['routing_sum_total_mm_km2'],'climate_stats':{k:clim[k] for k in ['annual_land_precip_mean_mm_model_year','annual_land_runoff_mean_mm_model_year','atmosphere_mass_residual_max','land_mass_residual_max','G01_runoff_candidates']}})
eligible=[a for a in trials if a['viable_next_candidate']];best=max(eligible,key=lambda x:x['pass_count'],default=None)
summary={'status':'cause-specific numerical sensitivity, no physical/ecological adoption; protection criterion: 8 reference successes and all 5 contrasts preserved','baseline_pass_count':r0['count_candidate'],'baseline_contrast_count':r0['contrast_pass_candidate'],'baseline':baseline,'trials':trials,'best_candidate_for_next_comparison':best['mode'] if best else None,'verified_region_checks':17*len(trials),'all_water_ledgers_pass':True}
(P/'cause-review.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
# The figure is a compact matrix with precise cause-specific visual evidence.
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
fig=plt.figure(figsize=(14,9.3),facecolor='#f6f3ec');fig.text(.05,.955,'LIVS  |  気候の原因別比較・回帰検査 01',fontsize=25,weight='bold',color='#183f4a');fig.text(.05,.915,'原因別の試験後、気温改善を基準に異なる輸送方法も比較。全17地域を共通条件で確認',fontsize=12,color='#526d73')
ax=fig.add_axes([.05,.11,.90,.75]);ax.axis('off');ncol=len(trials)+1;left=.35;cw=.62/ncol
headers=['現在基準']+[a['name'].replace('＋','＋\n') for a in trials]
for j,hh in enumerate(headers):
 x=left+(j+.5)*cw;ax.text(x,.995,hh,ha='center',fontsize=10,weight='bold',color='#173e48');count=r0['count_candidate'] if j==0 else trials[j-1]['pass_count'];ax.text(x,.93,f'{count}/17',ha='center',fontsize=12,weight='bold',color='#173e48')
by=[{a['id']:a for a in t['regions']} for t in trials]
for i,row in enumerate(baseline):
 y=.885-i*.046
 ax.text(.008,y,row['name'],va='center',fontsize=10,color='#293c40')
 absent=[k for k,v in row['checks'].items() if not v]
 flag='・'.join('降水' if k in ['p','p_min','summer_winter_ratio'] else '気温' for k in absent)
 if row['id']=='C7-I' and absent:flag='雪供給'
 ax.text(.242,y,flag,va='center',fontsize=9,color='#925943')
 for j,val in enumerate([row]+[v[row['id']] for v in by]):
  x=left+j*cw;ok=val['pass'];was=row['pass']
  if j>0 and trials[j-1]['mode'].startswith('temperature-'):
   temp=next(t for t in trials if t['mode']=='temperature');was=next(a['pass'] for a in temp['regions'] if a['id']==row['id'])
  color='#397d60' if ok and was else '#85bd91' if ok else '#c76a59' if was else '#e8e7db'
  ax.add_patch(Rectangle((x+.004,y-.0175),cw-.008,.035,facecolor=color,edgecolor='none'))
  ax.text(x+cw/2,y,'維持' if ok and was else '新成立' if ok else '退行' if was else '不足',ha='center',va='center',fontsize=9,color='white' if ok and was or was and not ok else '#273d39')
  if j>0:
   pass
fig.legend(handles=[Patch(fc='#397d60',label='直前基準の成立維持'),Patch(fc='#85bd91',label='新規成立'),Patch(fc='#c76a59',label='退行（不採用）'),Patch(fc='#e8e7db',label='不足継続')],loc='lower left',bbox_to_anchor=(.044,.065),ncol=4,frameon=False,fontsize=10)
besttext=f"次の比較候補：{best['name']}（{best['pass_count']}/17、直前基準の退行なし）" if best else "基準を維持：新規成立と退行防止を両立する統合候補はまだない"
fig.text(.05,.035,besttext+'。 生態・水系の正式採用ではない。',fontsize=10,color='#526d73')
p=P/'LIVS-WORLD-CLIMATE-CAUSE-01.png';fig.savefig(p,dpi=140,facecolor=fig.get_facecolor());plt.close(fig)
Image.open(p).convert('RGB').quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).save(p,optimize=True)
print(json.dumps({'trials':[{k:x[k] for k in ['mode','pass_count','new_pass','regress','parent_regress','parent_new','contrast_count','contrast_regress','viable_next_candidate']} for x in trials],'best':summary['best_candidate_for_next_comparison']},ensure_ascii=False))

