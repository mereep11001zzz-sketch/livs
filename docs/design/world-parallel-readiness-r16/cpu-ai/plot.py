import pathlib,json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
H=pathlib.Path(__file__).resolve().parent
fig,ax=plt.subplots(2,1,figsize=(10,6),layout='constrained')
real=[0,46.25,92.5,138.75,185];world=[0,6,12,18,24]
ax[0].plot(real,world,lw=3,marker='o',color='#207f9a')
ax[0].set(xlabel='現実の経過時間（分）',ylabel='世界時刻の進行（時間）',title='固定世界時計：1日24時間＝現実185分／物理60Hzは別系統',xticks=real,yticks=world)
ax[0].grid(alpha=.25)
d=json.load(open(H/'CLOCK-TESTS.json'))['evidence']['window_arbitration']
ax[1].step([r['clock'][2]/185 for r in d],[r['schedule'][0] for r in d],where='post',color='#26856b',lw=3,label='選択されたタスク')
ax[1].axvspan(72/185,144/185,alpha=.16,color='#a782bf',label='高優先タスクの時間窓')
ax[1].set(xlabel='世界の経過秒（短い実証窓）',ylabel='タスクID',yticks=[1,2],title='優先度だけでは開始しない：時間窓が開いてから自動調整')
ax[1].legend();ax[1].grid(alpha=.25)
fig.savefig(H/'R16-clock-window.png',dpi=150)
