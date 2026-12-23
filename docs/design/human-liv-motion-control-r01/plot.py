import csv, pathlib, math, json
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
out=pathlib.Path("outputs")
rows=list(csv.DictReader(open(out/"trace.csv"))); params=json.load(open(out/"parameters.json"))
font=FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
plt.rcParams["font.family"]=font.get_name()
plt.rcParams["axes.unicode_minus"]=False
fig,axs=plt.subplots(2,2,figsize=(12,8),layout="constrained")
fig.patch.set_facecolor("#f5f6f8")
colors={"A":"#2866b5","B":"#097c66","D":"#d07a23","reuse":"#a34d80"}
def trace(p,t,mode="adapt"):
    seq=[r for r in rows if (r["profile"],r["task"],r["mode"])==(p,t,mode)]
    return {k:np.array([float(r[k]) for r in seq]) for k in ["time_s","x_m","z_m","q1_rad","q2_rad","err_mm","force_N","penetration_mm"]}
ax=axs[0,0]
for p,mode,key in [("A","adapt","A"),("B","adapt","B"),("D","adapt","D"),("B","reuse_A","reuse")]:
    d=trace(p,"common",mode); ax.plot(d["x_m"],d["z_m"],color=colors[key],label=key,linewidth=2)
    a,b,*_=params["profiles"][p]; q1=d["q1_rad"][-1];q2=d["q2_rad"][-1]; x=a*math.cos(q1);z=a*math.sin(q1)
    ax.plot([0,x,d["x_m"][-1]],[0,z,d["z_m"][-1]],"o--",color=colors[key],alpha=.65,lw=1.3,ms=4)
ax.scatter(.43,.15,marker="*",s=190,color="#171b25",zorder=5,label="目標")
ax.set(xlabel="水平 [m]",ylabel="高さ [m]",title="01｜同じ目的・異なる構造と力",aspect="equal");ax.legend(fontsize=8,loc="lower right"); ax.grid(alpha=.18)
ax=axs[0,1]
for p,mode,key in [("A","adapt","A"),("B","adapt","B"),("D","adapt","D"),("B","reuse_A","reuse")]:
    d=trace(p,"common",mode);ax.plot(d["time_s"],d["err_mm"],label=key,color=colors[key],lw=2)
ax.axhspan(0,5,color="#097c66",alpha=.12);ax.set(xlabel="時刻 [s]",ylabel="目標からの距離 [mm]",title="02｜関節角の使い回しは失敗",ylim=(-10,580));ax.grid(alpha=.18);ax.legend(fontsize=8)
ax=axs[1,0]
for p in ["A","B"]:
    d=trace(p,"pad");ax.plot(d["time_s"],d["force_N"],label=p,color=colors[p],lw=2)
ax.set(xlabel="時刻 [s]",ylabel="接触法線力 [N]",title="03｜接触力は構造により変わる");ax.grid(alpha=.18);ax.legend()
ax=axs[1,1]
for p in ["A","B"]:
    d=trace(p,"pad");ax.plot(d["time_s"],d["penetration_mm"],label=p,color=colors[p],lw=2)
ax.axhline(2,color="#a34d80",ls="--",label="試験上限 2mm")
ax.set(xlabel="時刻 [s]",ylabel="接触面の侵入 [mm]",title="04｜柔らかい接触解の侵入を記録",ylim=(-.05,2.1));ax.grid(alpha=.18);ax.legend()
fig.suptitle("LIVS｜同じ意図から個別の動作を生成する設計検証\n非人体2関節治具・MuJoCo 3.3.7 実測（人体・実ゲームではない）",fontsize=17,fontweight="bold")
fig.savefig("motion-evidence.png",dpi=115)
