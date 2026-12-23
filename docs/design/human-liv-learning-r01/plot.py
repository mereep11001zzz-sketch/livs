import csv
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.font_manager import FontProperties
plt.rcParams["font.family"]=FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc").get_name()
plt.rcParams["axes.unicode_minus"]=False
rows=list(csv.DictReader(open("outputs/summary.csv")))
fig,axs=plt.subplots(2,2,figsize=(12,8),layout="constrained")
fig.patch.set_facecolor("#f5f6f8")
def read(s):
    x=[r for r in rows if r["series"]==s]
    return [np.array([float(r[k]) for r in x]) for k in ["step","median_error_mm","p10_error_mm","p90_error_mm"]]
def curve(ax,series,name,c):
    t,y,l,h=read(series);ax.plot(t,y,"o-",color=c,label=name,lw=2,ms=4);ax.fill_between(t,l,h,color=c,alpha=.13)
ax=axs[0,0];curve(ax,"practice","試行から学習","#11816e");curve(ax,"no_learning","学習なし","#bd736f")
ax.set(title="01｜同じ個体・練習の有無",xlabel="試行",ylabel="目標誤差 [mm]");ax.grid(alpha=.2);ax.legend()
def bars(ax,ss,labels,colors,title):
    ys=[read(s)[1][0] for s in ss]; ax.bar(range(len(ys)),ys,color=colors,width=.7)
    for i,y in enumerate(ys):ax.text(i,y+2,f"{y:.1f}",ha="center",fontsize=10)
    ax.set_xticks(range(len(ys)),labels);ax.set(ylabel="誤差 [mm]",title=title,ylim=(0,max(ys)*1.25+2));ax.grid(axis="y",alpha=.2)
bars(axs[0,1],["B_novice","B_transfer","C_guarded","C_bad_transfer"],["類似B\n初学","類似B\n経験利用","別系統C\n転用抑止","別系統C\n誤転用"],["#bd736f","#11816e","#11816e","#bd736f"],"02｜似た道具に応用、異なる道具には誤転用しない")
ax=axs[1,0];curve(ax,"practice","最初の学習","#2866b5");curve(ax,"relearn","90日後・再習得","#d38929")
ax.set(title="03｜経験を残して再習得（仮ルール）",xlabel="試行",ylabel="目標誤差 [mm]",xlim=(.7,8.3));ax.legend();ax.grid(alpha=.2)
bars(axs[1,1],["A_heldout","weak_body","new_life"],["経験あり\n未見目標","経験あり\n力不足","別の人生\n経験なし"],["#11816e","#d38929","#bd736f"],"04｜技能・身体・個体の履歴は別")
fig.suptitle("LIVS｜練習・応用・再習得と身体の限界\n人工ばね付きスライダー　32乱数種の中央値（帯は10～90百分位）",fontsize=17,fontweight="bold")
fig.savefig("learning-evidence.png",dpi=115)
