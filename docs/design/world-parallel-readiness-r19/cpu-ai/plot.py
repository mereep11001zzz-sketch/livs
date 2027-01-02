import pathlib,json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
H=pathlib.Path(__file__).resolve().parent;D=H/'../contract/evidence'
def rows(final,initial):
 p=D/final/'trace.jsonl'
 if not p.exists():p=D/initial/'trace.jsonl'
 return [json.loads(x) for x in p.read_text().splitlines()]
a=rows('A-main19','initial19-fixed');b=rows('A-important19','initial19-A-important')
fig,ax=plt.subplots(2,1,figsize=(11,7),layout='constrained')
t=[x['tick'] for x in a]
for j,col,lab in [(3,'#bd7851','物体A'),(4,'#318399','物体B')]:
 ax[0].plot(t,[x['bodies'][j]['pose'][0]-a[0]['bodies'][j]['pose'][0] for x in a],color=col,lw=2.5,label=lab,ls='--' if j==3 else '-',alpha=.8)
ax[0].axvspan(100,240,color='#8ea4b3',alpha=.15,label='別物体の同時実行hold')
ax[0].set(xlabel='物理tick（60Hz）',ylabel='対象物のX相対変位（mm）',title='同じ設計でも別の実物体：二人が独立して操作・完了');ax[0].legend();ax[0].grid(alpha=.2)
t=[x['tick'] for x in b]
ax[1].step(t,[1 if x['plans'][0][7] else 0 for x in b],where='post',color='#987bb4',lw=3,label='Ayaの重要な約束変更確認中')
ax[1].step(t,[2 if x['slots'][1][0]==2 else 0 for x in b],where='post',color='#3c8d74',lw=2.5,label='Renの独立した物理hold')
ax[1].axvline(130,ls='--',color='#777');ax[1].text(132,.8,'確認期限切れ\nAya元計画保持',fontsize=9)
ax[1].set(xlabel='共通物理tick（60Hz）',ylabel='確認1 / hold2',title='一人が確認待ちでも、もう一人と世界時間は進む',yticks=[0,1,2]);ax[1].legend();ax[1].grid(alpha=.2)
fig.savefig(H/'R19-two-livs-shared-slot.png',dpi=150)
