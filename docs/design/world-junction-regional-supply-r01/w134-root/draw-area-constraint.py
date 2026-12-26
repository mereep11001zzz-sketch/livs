import csv,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
j=json.load(open(P/'area-constraint-results.json'));c=list(csv.DictReader(open(P/'area-constraint-curves.csv')))
plt.rcParams['font.family']='Noto Sans CJK JP'
fig,axs=plt.subplots(1,2,figsize=(12,5.5));fig.subplots_adjust(left=.08,right=.98,bottom=.19,top=.83,wspace=.29)
for tol,color in [(0,'#263B46'),(.1,'#C98143'),(.5,'#4C90AA'),(3,'#51815D'),(5,'#8666A0')]:
 q=[x for x in c if float(x['area_tolerance_pct'])==tol]
 axs[0].plot([float(x['height_mm']) for x in q],[float(x['candidate_area_cm2']) for x in q],label=f'{tol:g}%上限仮説',color=color,lw=2)
for z,a in zip(j['anchors_z_m'],j['anchors_area_m2']):axs[0].scatter(z*1000,a*10000,c='black',s=20,zorder=9)
axs[0].set_title('同じ3断面・両区間体積を保持');axs[0].set_xlabel('高さ mm');axs[0].set_ylabel('外包断面積 cm²');axs[0].legend(fontsize=9);axs[0].grid(alpha=.2)
t=[x['area_tolerance_pct'] for x in j['results']];v=[x['max_discrete_second_derivative_m2_per_m2'] for x in j['results']]
axs[1].plot(t,v,'o-',color='#315571');axs[1].set_yscale('log');axs[1].grid(alpha=.2)
axs[1].set_title('面積許容幅と最大2階差分の最小値');axs[1].set_xlabel('旧線形面積に対する相対偏差上限 (%)');axs[1].set_ylabel('面積曲線の最大2階差分 (m²/m²)')
for x,y in [(t[0],v[0]),(t[2],v[2]),(t[4],v[4]),(t[7],v[7])]:axs[1].annotate(f'{y:,.1f}',(x,y),xytext=(9,7),textcoords='offset points',fontsize=9)
fig.suptitle('WORLD134｜固定面積・体積と滑らかさの両立限界（スカラー数値診断）',fontsize=17)
fig.text(.5,.05,'0.5mm格子の最適化。人体表面の曲率・立体形状・正式合格の閾値ではない。',ha='center',fontsize=10)
fig.savefig(P/'WORLD134-area-constraint.png',dpi=150)
