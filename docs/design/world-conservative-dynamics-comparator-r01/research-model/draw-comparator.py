from pathlib import Path
import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
p=Path(__file__).parent;q=json.loads((p/'model-comparison.json').read_text())
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','axes.unicode_minus':False,'font.size':12,'figure.facecolor':'white'})
fig,axes=plt.subplots(1,3,figsize=(15,5.8))
fig.suptitle('WORLD117｜独立GCM ExoPlaSimの実行成功（4日間）',fontsize=21,weight='bold',y=.96)
for k,label,col in [('earth','地球半径 / 365.25日年','#547f9e'),('livs','LIVS半径 / 56日年','#187b66')]:
 a=q['cases'][k]['daily'];day=[s['elapsed_days_end_of_step'] for s in a]
 for ax,field in zip(axes,['T2m_area_mean_C','max_wind_speed_m_s','water_vapor_path_area_mean_kg_m2']):
  v=np.array([s[field] for s in a]);v=v*1e6 if 'water_vapor' in field else v
  ax.plot(day,v,label=label,color=col,linewidth=2.4,marker='o')
for ax,title,unit in zip(axes,['地表付近の平均気温','全格子・全層の最大風速','大気水蒸気量の面積平均'],['°C','m/s','10^-6 kg/m²']):
 ax.set_title(title,fontsize=14); ax.set_ylabel(unit); ax.set_xlabel('計算経過日数');ax.set_xticks([1,2,3,4]);ax.grid(alpha=.25)
axes[0].legend(frameon=False,fontsize=10)
fig.text(.055,.085,'同一バイナリ・T21 32×64×10層・10分刻み・576ステップ。両方全海洋、実際に出力された4時点のみ。',fontsize=12)
fig.text(.055,.045,'初期の寒冷・乾燥状態からの起動試験。両方の降水は0。自転・重力共通、半径と年長を同時変更。LIVS地形・平衡気候・降雨の検証ではない。',fontsize=11,color='#a03b35')
fig.subplots_adjust(left=.075,right=.99,top=.83,bottom=.23,wspace=.38)
fig.savefig(p/'LIVS-WORLD117-ExoPlaSim-smoke.png',dpi=145);plt.close(fig)
