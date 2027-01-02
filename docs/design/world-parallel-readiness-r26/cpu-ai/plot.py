import pathlib,json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
H=pathlib.Path(__file__).resolve().parent;E=H.parent/'engine/evidence'
def data(n):
 r=[x for x in map(json.loads,(E/n/'trace.jsonl').read_text().splitlines()) if x['advanced']]
 return np.array([x['tick'] for x in r]),np.array([x['actual_state'] for x in r]),np.array([x['sessions'][-1]['contact_gate'] for x in r]),np.array([x['sessions'][-1]['group'][11] for x in r])
a,b,g,c=data('protect26');aa,bb,gg,cc=data('initial-protect26');aaa,bbb,ggg,ccc=data('second-protect26')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','axes.unicode_minus':False,'font.size':11})
fig,ax=plt.subplots(2,2,figsize=(14,8.2),layout='constrained');fig.patch.set_facecolor('#f5f7fa');fig.suptitle('R26｜実測接触の開始・荷重移行・再把持の確認',fontsize=19,fontweight='bold')
ax[0,0].plot(a,b[:,1],label='最終：制御降下',color='#1b7f5e',lw=2.3);ax[0,0].plot(aa,bb[:,1],label='初回失敗：荷重減少→落下',ls='--',color='#ce584f');ax[0,0].set(xlim=(1115,1600),ylabel='実測梁高さ [m]',title='動的支持の維持。落下原本を残す');ax[0,0].legend()
ax[0,1].plot(a,b[:,5]+b[:,6],label='両手平均反力合計',color='#1b7f5e',lw=2.4);ax[0,1].plot(a,b[:,7]+b[:,8],label='ベンチ平均反力合計',color='#8262ad',lw=2);ax[0,1].axhline(140,color='#777',ls=':');ax[0,1].set(xlim=(1500,1905),ylabel='反力 [N]',title='ベンチ支持→実際の両手全荷重に移行');ax[0,1].legend()
ax[1,0].step(a,g[:,10],where='post',label='左手：力接触epoch',color='#255fa0');ax[1,0].step(a,g[:,11],where='post',label='右手：力接触epoch',color='#e0a143')
for i,co in [(0,'#255fa0'),(1,'#e0a143')]:
 m=(a>=1600)&(a<=1905)&(b[:,110+i]>0);ax[1,0].scatter(a[m],g[m,10+i],color=co,s=35,zorder=3)
ax[1,0].axvline(1600,color='#888',ls=':');ax[1,0].set(xlim=(1550,1930),ylabel='観測した累積接触epoch',title='実力発生onsetを新規観測（旧epochの使い回しなし）');ax[1,0].legend()
ax[1,1].step(a,g[:,5],where='post',label='最終stage',color='#1b7f5e',lw=2.4);ax[1,1].step(aaa,ggg[:,5],where='post',label='中間：fresh onsetを消失',color='#ce584f',ls='--');ax[1,1].set(xlim=(1550,2700),yticks=[0,1,2,3,4,5,6,7],yticklabels=['準備','片手','両手/荷重未確定','連続全荷重','実際の搬送','保護','ベンチ静定','危険失敗'],title='現行接触＋30適格tickの後にだけ再搬送');v=ax[1,1].twinx();v.plot(a,c,color='#64748b',alpha=.7,label='最終適格移動累計');v.set_ylabel('適格移動 tick');ax[1,1].legend(loc='upper right');v.legend(loc='lower right')
for q in ax.flat:q.grid(alpha=.18);q.set_xlabel('物理 tick（60Hz）')
fig.savefig(H/'R26-contact-reengagement.png',dpi=135);print('実測記録からの図版')
