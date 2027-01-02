import pathlib,json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
H=pathlib.Path(__file__).resolve().parent
source=H/'../contract/evidence/A-main/trace.jsonl'
if not source.exists():source=H/'../contract/evidence/initial/trace.jsonl'
rows=[json.loads(l) for l in source.read_text().splitlines()]
t=[r['tick'] for r in rows]
fig,ax=plt.subplots(3,1,figsize=(11,8),layout='constrained',sharex=True)
ax[0].plot(t,[(r['clock'][2]-15984000)/185 for r in rows],color='#237998',lw=2.5)
ax[0].axhline(0,color='#747474',ls='--');ax[0].set(ylabel='日付境界からの世界秒',title='共通世界時計は物理tickごとに進む（実測）');ax[0].grid(alpha=.2)
ax[1].plot(t,[r['bodies'][2]['pose'][0] for r in rows],label='同一リヴのX実座標',color='#297f80')
feedback=[r for r in rows if r.get('route') and r['route']['feedback']]
ax[1].scatter([r['tick'] for r in feedback],[r['route']['to'][0] for r in feedback],s=10,color='#bc8c5c',label='50mm意図の完了')
ax[1].set(ylabel='X位置（mm）',title='経路意図と連続物理移動は別');ax[1].legend();ax[1].grid(alpha=.2)
ax[2].plot(t,[r['window'][6]/185 for r in rows],label='実行された作用時間',color='#488e77')
ax[2].plot(t,[r['window'][2]/185 for r in rows],ls='--',label='必要作用時間',color='#8056a0')
for r in rows:
 if r['result']=='effect_committed':ax[2].axvline(r['tick'],ls=':',color='#bd7554');ax[2].text(r['tick'],4,'物理証明＋時間\n→確定',ha='right',fontsize=9)
ax[2].set(xlabel='共通物理tick（60Hz）',ylabel='実行世界秒',title='到着／確認／空待ちは作用時間に含まれない')
ax[2].legend();ax[2].grid(alpha=.2)
fig.savefig(H/'R16-native-clock-contact.png',dpi=150)
