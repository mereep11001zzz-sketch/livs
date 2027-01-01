import json,pathlib,numpy as np
from matplotlib import pyplot as plt,font_manager
HERE=pathlib.Path(__file__).resolve().parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
fig,axs=plt.subplots(1,2,figsize=(11,5.3),dpi=145)
fig.suptitle('LIVS R13｜動く障害・固定障害と単一目標',fontsize=21,fontweight='bold')
names=[('initial-main','初回260＋固定視線','#E9A635'),('final-main','最終270＋自律視線','#00996B'),('final-stationary','固定障害120','#8493A5')]
for name,label,col in names:
 a=json.load(open(HERE/('NATIVE-'+name+'.json')));p=np.array([a['steps'][0]['before']]+[r['after'] for r in a['steps']])/1000
 axs[0].plot(p[:,0],p[:,1],lw=2,color=col,label=label,alpha=.9);axs[0].scatter(*p[-1],s=50,color=col)
axs[0].scatter([7.15],[1.4],s=150,color='#F1C40F',edgecolor='black',marker='*',label='単一目標')
axs[0].set_title('実変位した経路・終点',fontsize=14,loc='left');axs[0].set_xlabel('室内X (m)');axs[0].set_ylabel('室内Z (m)');axs[0].axis('equal');axs[0].grid(alpha=.18);axs[0].legend(loc='lower left',fontsize=8)
x=np.arange(3)
for i,(k,label,c) in enumerate([('moves','実移動','#00996B'),('wait','WAIT','#8292A6')]):
 val=[json.load(open(HERE/('NATIVE-'+n+'.json')))[k] for n,_,_ in names]
 bar=axs[1].bar(x+(i-.5)*.33,val,.33,color=c,label=label);axs[1].bar_label(bar,padding=3,fontsize=10)
axs[1].set_xticks(x,labels=['初回未達','最終到着','固定未達']);axs[1].set_ylim(0,580);axs[1].legend(loc='upper left',fontsize=10);axs[1].grid(axis='y',alpha=.18);axs[1].set_title('各500回の意思決定（阻止0）',fontsize=14,loc='left');axs[1].text(1,540,'tick288 到着',ha='center',color='#00996B',fontsize=11)
fig.subplots_adjust(left=.08,right=.97,top=.84,bottom=.20,wspace=.24)
fig.text(.04,.04,'可動制御時間と視線探索を同時変更。寄与の分離は未確認。固定障害は探索予算内で未達。\n同じclear分類の時間再試行成功は別の合成試験で確認。最終実体の到着はその時間規則によるものではない。',fontsize=9)
fig.savefig(HERE/'R13-native-dynamic.png',bbox_inches='tight')
