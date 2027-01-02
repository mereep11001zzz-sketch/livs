import matplotlib
matplotlib.use('Agg')
from matplotlib import font_manager as fm
import matplotlib.pyplot as plt,json,gzip,pathlib, numpy as np
P=pathlib.Path(__file__).parent;R=P.parent/'engine/evidence'
fm.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams.update({'font.family':'Noto Sans CJK JP'})
def data(n):
 p=R/n/'physical.jsonl'
 if not p.exists():p=p.with_suffix('.jsonl.gz')
 with (gzip.open(p,'rt') if p.suffix=='.gz' else p.open()) as f:return [a for l in f if (a:=json.loads(l))['zone']==101]
normal=data('normal');x=np.array([(r['global']-2349)/60 for r in normal]);s=np.array([r['state']for r in normal])
fig,a=plt.subplots(2,1,figsize=(12.4,8.1),constrained_layout=True)
a[0].plot(x,s[:,5]+s[:,6],lw=2.6,label='手からの支持力',c='#087d72')
a[0].plot(x,s[:,7]+s[:,8],lw=2.6,label='台からの支持力',c='#4274ba')
a[0].axhline(140,ls='--',c='#777',lw=1,label='物体重量 140 N');a[0].axvline((2806-2349)/60,ls='--',c='#6f42a9',lw=2,label='新規解放記録')
a[0].axvspan((3014-2349)/60,12,color='#808080',alpha=.13,label='休眠（55 tick）');a[0].set_xlim(0,12);a[0].set_ylabel('力 (N)');a[0].legend(ncol=3,frameon=False,loc='lower left');a[0].set_title('正常：成果確定後も支持を維持し、台に荷重を移してから手を離す',loc='left',fontsize=15)
colors=['#087d72','#c13d4f','#e08b2e','#8366ac','#555']
for n,color,lab in zip(('normal','partial-consent','disconnect','unsupported','expired'),colors,('正常','同意不足','途中離脱','支持指令なし','期限切れ')):
 r=data(n);a[1].plot([(v['global']-2349)/60 for v in r],[v['state'][128] for v in r],label=lab,c=color,lw=1.8)
a[1].set_title('負例：支持できない条件では落下・衝撃が生じる。解放成功と扱わない。',loc='left',fontsize=15)
a[1].set_xlabel('成果確定後の物理実時間（秒）');a[1].set_ylabel('台の各tick内最大反力 (N)');a[1].set_xlim(0,12);a[1].legend(ncol=5,loc='upper right',frameon=False)
fig.suptitle('LIVS R28 ｜ 同一物体の実エンジン荷重移行',fontsize=22,weight='bold',x=.02,ha='left')
fig.savefig(P/'R28-release-physical.png',dpi=135,bbox_inches='tight')
