import numpy as np,json,matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'Noto Sans CJK JP','axes.unicode_minus':False,'svg.fonttype':'path','font.size':12,'figure.facecolor':'white'})
def save(f,n):f.savefig(n+'.png',dpi=160,bbox_inches='tight');f.savefig(n+'.svg',bbox_inches='tight');plt.close(f)
a=json.load(open('audit-results.json'));b=json.load(open('bounded-results.json'));r=json.load(open('sectional-results.json'));p=json.load(open('pysdm-results.json'));s=np.load('pysdm-profiles.npz');box=np.load('box-series.npz');phy=json.load(open('rain-breakup-results.json'))
names=['晴天','暖雲','過冷却','混相','冷雪','暖層通過','乾燥雪','均質凍結'];x=np.arange(8)
fig,ax=plt.subplots(figsize=(10,5.4));ax.bar(x-.25,[q['R11_time']/60 for q in a['compare']],.25,color='#889ab7',label='R11 代表径');ax.bar(x,[q['R12_time']/60 for q in a['compare']],.25,color='#159d91',label='R12 分布（48区間）')
for j,q in enumerate(a['compare']):
 matches=[v for v in b if v['case']==q['case'] and v['n']==80 and v['B']==64]
 if matches:ax.bar(j+.25,matches[0]['time_s']/60,.25,color='#dc9b40',label='R12 有限初期分布（64区間）' if j==4 else None)
ax.axhline(30,color='black',lw=1,ls='--',label='完走 30世界分');ax.set_xticks(x,names);ax.set_ylim(0,34);ax.set_ylabel('完走・停止までの計算時間（世界分）');ax.set_title('混相・均質凍結は完走、雪の分布上限は未解決',fontweight='bold');ax.grid(axis='y',alpha=.22);ax.legend(loc='upper center',bbox_to_anchor=(.5,-.13),ncol=2,fontsize=10);fig.tight_layout();save(fig,'column-duration')
fig,axs=plt.subplots(1,2,figsize=(10,4.8))
for i,frag in enumerate([False,True]):
 ax=axs[i];H=box['B96-dt0.5-frag'+str(float(frag))];ax.plot(H[:,0],H[:,2]/1e6,color='#222222',ls='--',lw=2,label='解析解')
 ax.plot(H[:,0],H[:,1]/1e6,color='#149d92',lw=2,label='R12 分布96区間')
 for j,seed in enumerate([17,53,91]):
  ph=s[f'4000-{seed}-{frag}-history'];ax.plot(ph[:,0],ph[:,1]/1e6,color='#6589b8',alpha=.45,label='PySDM 4000代表粒子×3' if j==0 else None)
 ax.set_title(['凝集：2個→1個','破砕：2個→3個'][i],fontweight='bold');ax.set_xlabel('世界秒');ax.set_ylabel('個数（百万）');ax.grid(alpha=.22)
axs[0].legend(fontsize=9);fig.suptitle('定数衝突核：独立解析解・粒子法との照合',fontweight='bold');fig.text(.07,.015,'固定の衝突率・等分割という対照試験。自然雲の破砕率を保証するものではない。',fontsize=10);fig.tight_layout(rect=[0,.05,1,.93]);save(fig,'coag-breakup-analytic')
fig,axs=plt.subplots(1,2,figsize=(10,4.8))
for i,br in enumerate([False,True]):
 ax=axs[0];v=next(v for v in phy if v['key']==f'candidate-96-{br}');yy=[v['final_N']/1000,np.mean([x['final_N'] for x in phy if x['model']!='candidate' and x['n_sd']==4000 and x['breakup']==br])/1000];ax.bar(np.array([0,1])+(.15 if br else -.15),yy,.30,label='破砕あり' if br else '破砕なし',color='#149d92' if br else '#8c9db8')
ax.set_xticks([0,1],['R12 近似','PySDM 実行']);ax.set_ylabel('600秒後の個数（千）');ax.set_title('雨滴の個数変化に大きな差',fontweight='bold');ax.legend();ax.grid(axis='y',alpha=.22)
b=json.load(open('box-controls.json'))['boxes'];B=[32,48,64,96];v=[max(x['max_second_moment_relative'] for x in b if x['B']==n and x['forced_fragment']==0)*100 for n in B];ax=axs[1];ax.plot(B,v,'-o',color='#bc6533',lw=2.4);ax.axhline(3,ls='--',color='#333',label='合格基準3%');ax.set_xticks(B);ax.set_xlabel('粒径区間数');ax.set_ylabel('二次モーメント最大誤差 (%)');ax.set_title('質量・個数が合っても分布は違う',fontweight='bold');ax.legend();ax.grid(alpha=.22)
fig.suptitle('物理モデル採用を止めた理由',fontweight='bold');fig.text(.07,.01,'左：同一初期雨滴、速度・効率・破砕モデルは異なる。右：定数衝突核の独立解析解。',fontsize=10);fig.tight_layout(rect=[0,.05,1,.93]);save(fig,'remaining-errors')
