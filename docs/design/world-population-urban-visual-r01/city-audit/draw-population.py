import json,pathlib,sys
from matplotlib import pyplot as plt,font_manager
from matplotlib.ticker import MultipleLocator
from matplotlib.patches import Patch
p=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '/tmp/livs-w104-city-audit/city-catchment-audit.json')
d=json.load(open(p));rows={r['country_id']:r for r in d['rows']}
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
groups=[('欧州の地理モデル11国',['N10','P032','P111','P104','P109','P102','P099','N11','N12','N13','N14']),('その他7代表国',['N08','N06','N15','N18','N21','N25','N28'])]
fig,ax=plt.subplots(1,2,figsize=(17,9),gridspec_kw={'width_ratios':[1.14,1]});fig.patch.set_facecolor('#f7f6f2')
for a,(title,ids) in zip(ax,groups):
 a.set_facecolor('#f7f6f2');r=[rows[i] for i in ids];y=list(range(len(r)));old=[x['baseline_population']/1e6 for x in r];new=[x['candidate_population']/1e6 for x in r];mx=max(old+new)
 a.barh([i-.17 for i in y],old,height=.30,color='#9caeb7');a.barh([i+.17 for i in y],new,height=.30,color='#236d70')
 for i, (v,w) in enumerate(zip(old,new)):
  a.text(v+mx*.012,i-.17,f'{v:.2f}',va='center',fontsize=9,color='#444')
  a.text(w+mx*.012,i+.17,f'{w:.2f}',va='center',fontsize=9,color='#174f50')
 a.set_yticks(y,[x['real_model']+' → '+x['LIVS_name'] for x in r],fontsize=10)
 a.invert_yaxis();a.set_xlim(0,mx*1.18);a.set_title(title,fontsize=17,pad=15,fontweight='bold');a.set_xlabel('人口（百万人）',fontsize=11);a.grid(axis='x',alpha=.22);a.set_axisbelow(True)
 for e in a.spines.values():e.set_visible(False)
 a.tick_params(axis='both',length=0)
fig.suptitle('LIVS WORLD104｜国別人口の初期配分と比較候補',fontsize=23,fontweight='bold',y=.965)
fig.text(.5,.91,'全172国・世界5億人・都市3.5億人は維持／現実人口と自然条件の比較候補（未採用）',ha='center',fontsize=13)
fig.legend(handles=[Patch(color='#9caeb7',label='W72 現行候補'),Patch(color='#236d70',label='W104 screened 比較候補')],loc='lower center',bbox_to_anchor=(.5,.035),frameon=False,ncol=2,fontsize=11)
fig.subplots_adjust(left=.21,right=.98,wspace=.62,top=.83,bottom=.13)
fig.savefig(p.parent/'population-18-comparison.png',dpi=160,bbox_inches='tight');plt.close(fig)
