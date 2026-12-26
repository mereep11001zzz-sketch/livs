"""Compare same-L actual numerical tests; no Earth-calendar conversion."""
import sys,json,pathlib,numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
p,o=map(pathlib.Path,sys.argv[1:]);j=json.load(open(p));rs=j['cases'];names={'W109-L':'現行L','baseline-replay':'基準再現','diffusion-zero':'等方拡散なし','monsoon-zero':'G01季節風なし','both-zero':'拡散・G01季節風なし','oro-zero':'地形性凝結なし','oro-half':'地形性凝結半分','evap-half':'海面蒸発50%','evap-75':'海面蒸発75%','subsidence':'亜熱帯背景凝結低減','trace':'海由来追跡（現行）'}
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']=font_manager.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name()
rs=[r for r in rs if r['case'] not in ['baseline-replay','trace']]
labels=[names.get(r['case'],r['case']) for r in rs];y=np.arange(len(rs));refs=['OMN','ARE','KWT','QAT','PSX'];cn=['サーヴェル\n（オマーン）','ラデーヴァ\n（UAE）','タルミール\n（クウェート）','カディーム\n（カタール）','テルマリス\n（パレスチナ地域）'];v=np.array([[next(x['mean_P_mm_model_year'] for x in r['new5'] if x['reference']==k) for k in refs] for r in rs])
fig,(ax,bx,cx)=plt.subplots(1,3,figsize=(16,6),gridspec_kw={'width_ratios':[3.5,1.2,1.05]})
im=ax.imshow(v,cmap='YlGnBu',aspect='auto',vmin=0,vmax=max(1600,np.max(v)))
for i in range(v.shape[0]):
 for k in range(v.shape[1]):ax.text(k,i,f'{v[i,k]:,.0f}',ha='center',va='center',fontsize=11,color='white' if v[i,k]>np.max(v)*.65 else '#18232b')
ax.set_xticks(range(5),cn,fontsize=10);ax.set_yticks(y,labels);ax.set_title('新5国｜年間降水柱の比較（mm/モデル年）',weight='bold');fig.colorbar(im,cax=fig.add_axes([.22,.14,.40,.025]),orientation='horizontal')
val=np.array([r['old17_pass'] for r in rs]);val2=np.array([r['five_contrasts_pass'] for r in rs]);bx.barh(y,val,color=np.where(val==17,'#429085','#ce8c4d'),height=.5,label='旧17地域');bx.scatter(val2,y,color='#254e70',label='旧5対照',s=34,zorder=4)
for i,(a,b) in enumerate(zip(val,val2)):bx.text(a+.2,i,f'{a}/17',va='center',fontsize=10)
bx.set_yticks(y,['']*len(y));bx.invert_yaxis();bx.set_xlim(0,19.5);bx.set_xlabel('成立検査の件数');bx.set_title('旧来の回帰検査',weight='bold');bx.grid(axis='x',alpha=.2);bx.set_ylim(len(y)-.5,-.5);bx.legend(loc='upper center',bbox_to_anchor=(.5,-.22),frameon=False,ncol=2,fontsize=9)
regional=json.load(open(p.parent/'regions/all-ablation-evaluation.json'))
mapping={'W109-L':'livs-w110-baseline','diffusion-zero':'diffusion-zero','monsoon-zero':'monsoon-zero','both-zero':'both-zero','oro-zero':'zero','evap-half':'scale-.5','evap-75':'scale-.75','subsidence':'subsidence'}
scores={x['input'].split('/')[-2]:x['split_results']['all']['passed'] for x in regional['results']}
vv=[scores[mapping[r['case']]] for r in rs];cx.barh(y,vv,height=.5,color='#6d8fa1')
for i,v in enumerate(vv):cx.text(v+.35,i,f'{v}/30',va='center',fontsize=10)
cx.set_ylim(len(y)-.5,-.5);cx.set_yticks(y,['']*len(y));cx.set_xlim(0,34);cx.set_xlabel('通過項目数');cx.set_title('新5国・詳細30項目',weight='bold');cx.grid(axis='x',alpha=.2)
fig.suptitle('WORLD110｜地形は同じまま、雨の原因を切り分ける',fontsize=19,weight='bold');fig.text(.5,.015,'雨量は実測値ではない。値が小さくなっただけでは新5国・生態・世界の合格とはしない。',ha='center',fontsize=11);fig.subplots_adjust(left=.15,right=.98,bottom=.25,top=.82,wspace=.12);fig.savefig(o,dpi=160,bbox_inches='tight');plt.close(fig)
