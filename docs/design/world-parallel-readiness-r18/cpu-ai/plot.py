import pathlib,json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
H=pathlib.Path(__file__).resolve().parent;D=H/'../contract/evidence'
source=D/'A-main/trace.jsonl'
if not (D/'A-main/route.bin').exists():source=D/'initial2/trace.jsonl'
r=[json.loads(l) for l in source.read_text().splitlines()]
ticks=[x['tick'] for x in r]
fig,ax=plt.subplots(3,1,figsize=(11,8),layout='constrained',sharex=True)
for j,color,label in [(3,'#b87948','物体A x'),(4,'#5379a9','物体B x')]:
 ax[0].plot(ticks,[x['bodies'][j]['pose'][0] for x in r],label=label,color=color,lw=2)
ax[0].plot(ticks,[x['bodies'][4]['pose'][2] for x in r],label='物体B z',color='#60a890',lw=2)
ax[0].set(ylabel='実物理位置（mm）',title='A作用でBも付随移動するが、Bの開始状態は後で新しく測る');ax[0].legend();ax[0].grid(alpha=.2)
for task,col,label in [(18001,'#bf7c48','A初回'),(18002,'#9d77b8','A後続'),(18003,'#3c8a98','B')]:
 def st(x):
  f=next((f for f in x['tasks'] if f['id']==task),None);return f
 ax[1].step(ticks,[1 if st(x) and st(x)['binding'][8] else 0 for x in r],where='post',lw=1.6,label=label+' 予約',color=col,alpha=.6)
 ax[1].step(ticks,[2 if x['hold']==task else 0 for x in r],where='post',lw=2.5,label=label+' 物理hold',color=col)
 ax[2].plot(ticks,[st(x)['window'][6]/185 if st(x) else 0 for x in r],label=label+' 自分の実行時間',color=col,lw=2)
ax[1].set(ylabel='予約1 / 物理hold2',yticks=[0,1,2],title='暦上の予約は並行、同じリヴの物理実行は一つだけ');ax[1].legend(ncol=3,fontsize=8);ax[1].grid(alpha=.2)
ax[2].axhline(1440/185,ls='--',color='#777',label='必要作用時間');ax[2].set(xlabel='共通物理tick（60Hz）',ylabel='実行世界秒',title='付随変位で別対象の作用完了を確定しない');ax[2].legend();ax[2].grid(alpha=.2)
for a in ax:a.axvline(350,ls=':',color='black',alpha=.6)
fig.savefig(H/'R18-object-booking-hold.png',dpi=150)
