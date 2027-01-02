import pathlib,json,numpy as np
from matplotlib import pyplot as plt,font_manager
HERE=pathlib.Path(__file__).resolve().parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
fig,axs=plt.subplots(2,1,figsize=(10.5,8.5),dpi=145)
fig.suptitle('LIVS R14｜同じ未完タスクと、観測による再開',fontsize=22,fontweight='bold')
ax=axs[0]
for name,label,col,style in [('main','直接clearを観測','#00996B','-'),('hidden','隠れた解除','#E5A338','--'),('blocked','阻止のまま','#8292A6',':'),('expired','期限420','#C45E4B','-.')]:
 d=json.load(open(HERE/('NATIVE-'+name+'.json')));s=d['steps']
 ax.step([x['tick']+1 for x in s],[x['task'][1] for x in s],where='post',label=label,color=col,lw=2.5,ls=style)
ax.set_title('タスク14001の実行状態：主目的完了は直接観測の枝だけ',fontsize=14,loc='left');ax.set_yticks([1,2,3,4,5],labels=['本来行動','保留未完','代替移動','本来完了','期限切れ']);ax.set_ylim(.75,5.25);ax.set_xlabel('権威 tick');ax.grid(alpha=.18);ax.legend(loc='upper left',fontsize=9)
for x,txt in [(166,'主目的保留'),(183,'代替地点到着'),(422,'観測→再開'),(450,'主目的完了')]:ax.axvline(x,color='#C9D1D7',lw=.9,ls=':')
ax=axs[1]
for name,label,col in [('blocked','固定/隠れ解除の待機地点','#8292A6'),('main','直接clearを観測→本来到着','#00996B')]:
 d=json.load(open(HERE/('NATIVE-'+name+'.json')));p=np.array([d['steps'][0]['before']]+[x['after'] for x in d['steps']])/1000
 ax.plot(p[:,0],p[:,1],lw=2.5,color=col,label=label)
ax.scatter([6.1],[1.8],s=100,color='#0968C8',marker='o',label='許可済み代替地点')
ax.scatter([7.15],[1.4],s=150,color='#EABD2D',edgecolor='black',marker='*',label='元の目的地')
ax.set_title('実変位した経路。代替到着は元の完了と区別',fontsize=14,loc='left');ax.set_xlabel('室内X (m)');ax.set_ylabel('室内Z (m)');ax.axis('equal');ax.grid(alpha=.18);ax.legend(loc='lower left',fontsize=9,ncol=2)
fig.subplots_adjust(left=.15,right=.96,bottom=.14,top=.86,hspace=.5)
fig.text(.04,.045,'160 frontier移動で保留166、代替到着183、直接観測による再開422、本来完了450。\n限定W142の移動タスク。食事・仕事・本人同意・全世界実装の完了を主張しない。',fontsize=10)
fig.savefig(HERE/'R14-native-task.png',bbox_inches='tight')
