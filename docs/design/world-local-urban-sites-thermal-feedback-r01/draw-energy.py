import numpy as np,matplotlib,pathlib,json,sys
matplotlib.use('Agg')
from matplotlib import pyplot as plt,font_manager
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':11,'figure.facecolor':'#f8f9fa'})
r=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'w121-sphere'));from energy import *
x=np.load(r/'w121-sphere/energy-arrays.npz');m=EnergyMesh(2);lat=np.degrees(np.arcsin(m.r[:,2]));w=m.area;b=np.linspace(-90,90,13);y=(b[:-1]+b[1:])/2
def prof(k,kind):
 X=x[k]; arr=[]
 for layer in X:
  U,v,T,ke,p=m.decode_energy(layer,0);value=T if kind=='T' else dot(v,m.north)
  arr.append([np.average(value[(lat>=a)&(lat<c)],weights=w[(lat>=a)&(lat<c)]) if np.any((lat>=a)&(lat<c)) else np.nan for a,c in zip(b[:-1],b[1:])])
 return np.array(arr)
fig,ax=plt.subplots(2,2,figsize=(12.5,8.4),dpi=145,layout='constrained')
for k,ls,label in [('thermal_pressure_initial','--','開始'),('thermal_pressure_final','-','1時間後')]:
 for i,c in enumerate(['#b66c38','#246e96']):
  ax[0,0].plot(y,prof(k,'T')[i],ls=ls,color=c,marker='o',ms=3,label=('下層' if i==0 else '上層')+' '+label)
  ax[0,1].plot(y,prof(k,'v')[i],ls=ls,color=c,marker='o',ms=3,label=('下層' if i==0 else '上層')+' '+label)
ax[0,0].set(title='温度差を与えた時の実計算',xlabel='緯度 °',ylabel='温度 K');ax[0,1].set(title='温度差から生じた南北風',xlabel='緯度 °',ylabel='北向き成分 m/s')
for a in ax[0]:a.legend(fontsize=9,ncols=2);a.grid(alpha=.25)
j=json.load(open(r/'w121-sphere/energy-review.json'));q=j['results']['pure_vertical_mix'];vals=[-q['kinetic_removed_J']/1e19,q['internal_gain_J']/1e19];a=ax[1,0];a.bar(['運動エネルギー減少','内部エネルギー増加'],vals,color=['#c47449','#317c8f'],width=.6);a.axhline(0,color='#555');a.set(title='上下混合：同じエネルギーが熱に戻る',ylabel='変化（10¹⁹ J）')
for i,v in enumerate(vals):a.text(i,v+(0.2 if v>0 else -0.25),f'{v:+.4f}',ha='center',va='bottom' if v>0 else 'top')
a.set_ylim(-6.4,6.4);a.grid(axis='y',alpha=.25)
a=ax[1,1];ac=j['results']['acoustic'];a.loglog([x['cells'] for x in ac],[x['normalized_mass_error'] for x in ac],marker='o',label='面密度',color='#317c8f');a.loglog([x['cells'] for x in ac],[x['normalized_velocity_error'] for x in ac],marker='o',label='風速',color='#c47449');a.set(title='球面音波の解析解への収束',xlabel='球面セル数',ylabel='正規化誤差');a.grid(alpha=.25);a.legend()
fig.suptitle('WORLD121｜温度・風・熱還元の双方向検証（23/23）\n2層の平坦球面理想気体実験／実際の成層・湿潤大気・地形は未統合',fontsize=16,weight='bold')
fig.savefig(r/'w121-root/LIVS-WORLD121-energy-feedback.png',bbox_inches='tight')
