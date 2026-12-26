import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt,font_manager
import numpy as np,json,pathlib
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':11,'figure.facecolor':'#f8f9fa'})
root=pathlib.Path(__file__).resolve().parents[1];x=np.load(root/'w120-sphere/layered-arrays.npz');r=x['r'];lat=np.degrees(np.arcsin(r[:,2]));e=np.cross(np.tile([0.,0.,1.],(len(r),1)),r);e/=np.linalg.norm(e,axis=1)[:,None];w=x['area'];b=np.linspace(-90,90,19);y=(b[:-1]+b[1:])/2
def profile(U):
 v=U[:,:,1:4]/U[:,:,0,None]; u=np.sum(v*e[None],axis=2)
 return np.array([[np.average(z[(lat>=a)&(lat<c)],weights=w[(lat>=a)&(lat<c)]) if np.any((lat>=a)&(lat<c)) else np.nan for a,c in zip(b[:-1],b[1:])] for z in u])
A=profile(x['coupled_shear_initial']);B=profile(x['coupled_shear_final'])
s=json.load(open(root/'w120-sphere/layered-review.json'));q=json.load(open(root/'w120-coupling-bridge/bridge-review.json'))
fig,ax=plt.subplots(2,2,figsize=(12.8,8.1),dpi=150,layout='constrained')
for a,P,title in zip(ax[0],[A,B],['開始時：上下の層で別々の風','6時間後：層間交換で風が近づく']):
 a.plot(y,P[0],label='下層',color='#b66c38',marker='o',ms=4);a.plot(y,P[1],label='上層',color='#246e96',marker='o',ms=4);a.axhline(0,color='#888',lw=.7);a.set(title=title,xlabel='緯度 °',ylabel='東向き風 m/s');a.set_ylim(-10,20);a.grid(alpha=.25);a.legend()
bars=['水平輸送後\n質量・水分の一致','鉛直交換後\n質量・水分の一致','水平輸送後\n全体の熱収支等','鉛直交換後\n全体の熱収支等']; vals=[q['horizontal_m_Q_match_rel'],q['after_vertical_m_Q_match_rel'],q['horizontal_global_mass_water_tracer_energy_rel'],q['after_vertical_global_mass_water_tracer_energy_rel']]
a=ax[1,0];a.barh(bars[::-1],vals[::-1],color=['#417e98','#417e98','#c38353','#c38353']);a.set(title='実際の球面流束 → 熱力学柱（20セル・45秒）',xlabel='相対残差');a.set_xlim(0,5.5e-16)
for j,val in enumerate(vals[::-1]):a.text(val+0.08e-16,j,f'{val:.2e}',va='center',fontsize=9)
a=ax[1,1];a.axis('off');a.text(.05,.89,'水平・鉛直の接続検査',fontsize=16,weight='bold',transform=a.transAxes);a.text(.05,.70,'35 / 36　球面2層',color='#235f7c',fontsize=18,weight='bold',transform=a.transAxes);a.text(.05,.57,'静止時の微小運動エネルギー誤差 1件',fontsize=12,transform=a.transAxes);a.text(.05,.41,'16 / 16　独立熱力学柱',color='#235f7c',fontsize=18,weight='bold',transform=a.transAxes);a.text(.05,.26,'実流束から熱力学への一方向伝達：合格',fontsize=12,transform=a.transAxes);a.text(.05,.08,'熱から風への逆作用、運動エネルギーの熱への還元は未実施',fontsize=10,transform=a.transAxes)
fig.suptitle('WORLD120｜上下2層の大気を実計算で接続\n単純化した物理検証であり、全球気候の完成ではない',fontsize=17,weight='bold')
fig.savefig(root/'w120-root/LIVS-WORLD120-atmosphere.png',bbox_inches='tight')
