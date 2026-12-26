from pathlib import Path
import numpy as np,json, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from physical_column import *
p=Path(__file__).parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','axes.unicode_minus':False,'font.size':12,'figure.facecolor':'white'})
review=json.loads((p/'column-review.json').read_text())
fig,axs=plt.subplots(1,3,figsize=(15,6.7))
fig.suptitle('WORLD116｜物理水柱（静的検証）',fontsize=22,weight='bold',y=.97)
ax=axs[0]
cases=[('温暖海面 30°C',30,0,'#c96d27'),('標高2500m・0°C',0,2500,'#397e96'),('標高8000m・−30°C',-30,8000,'#565baf')]
for label,t,z,col in cases:
 c=build_column(t,1,z);ps=float(c['surface_pressure_Pa'])
 pp=np.linspace(ps,.3*ps,180);tt=(t+273.15)*(pp/ps)**K;zz=z+(t+273.15-tt)/GAMMA
 ax.plot(pp/100,zz/1000,color=col,label=label,linewidth=2.6)
 ax.scatter(c['p_interfaces_Pa']/100,c['height_interfaces_m']/1000,color=col,s=22)
 ax.axhline(z/1000,color=col,linewidth=.6,alpha=.5,linestyle=':')
ax.set_xlabel('圧力 (hPa)');ax.set_ylabel('高度 (km)');ax.set_title('地表圧から層を定義',fontsize=15);ax.invert_xaxis();ax.grid(alpha=.2);ax.legend(loc='upper right',fontsize=9,frameon=False)
ax=axs[1]
x=np.arange(3)
v=[build_column(t,1,z)['capacity_mm'] for _,t,z,_ in cases]
lo=np.array([a[0] for a in v]);hi=np.array([a[1] for a in v])
ax.bar(x,lo,label='下層',color='#277d91');ax.bar(x,hi,bottom=lo,label='上層',color='#9dbcc9')
ax.set_xticks(x,['海面\n30°C','2500m\n0°C','8000m\n−30°C'])
ax.set_ylabel('飽和水柱容量 (mm)');ax.set_title('水柱量は空気質量と飽和比湿から',fontsize=13);ax.grid(axis='y',alpha=.2);ax.legend(frameon=False)
for i,n in enumerate(lo+hi):ax.text(i,n+2,f'{n:.2f}',ha='center')
ax.set_ylim(0,91)
ax=axs[2]
labs=['850→700','850→500'];obs=[review['IGRA']['metrics'][k]['median_obs_qratio'] for k in ['700','500']];pred=[review['IGRA']['metrics'][k]['median_constant_sat_fraction_qratio_proxy'] for k in ['700','500']]
x=np.arange(2);w=.32
a=ax.bar(x-w/2,obs,w,label='IGRA 実測比',color='#1b3656');b=ax.bar(x+w/2,pred,w,label='一定飽和率の代理比',color='#cd8e45');ax.bar_label(a,fmt='%.3f',padding=4);ax.bar_label(b,fmt='%.3f',padding=4)
ax.set_xticks(x,labs);ax.set_ylabel('上層 / 下層の比湿比');ax.set_title('観測：飽和率は一定でない',fontsize=15);ax.set_ylim(0,.83);ax.grid(axis='y',alpha=.2);ax.legend(loc='upper right',frameon=False,fontsize=9)
fig.text(.05,.075,'実際のD地形 4季節×300×600×25ネイティブ柱：質量残差 8.2e-12 kg/m²、人工飽和調整残差 0 mm。',fontsize=12,color='#204c48')
fig.text(.05,.036,'静的・固定温度の物理近似。実際の気象力学、潜熱フィードバック、降水の合格を示していない。右図はIGRA 2001–2020条件付き圧力面診断。',fontsize=10,color='#4a4a4a')
fig.subplots_adjust(left=.075,right=.98,bottom=.20,top=.87,wspace=.42);fig.savefig(p/'LIVS-WORLD116-physical-column.png',dpi=145);plt.close(fig)
