import csv,json,math,itertools
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
P=Path(__file__).resolve().parent
D=json.loads((P/"source-data.json").read_text())
rib=D["rib"]; pelvis=D["pelvis"]; segments=D["segments"]; hd=D["hd"]; ac=D["ac"]
def save(name,header,rows):
    with (P/name).open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f);w.writerow(header);w.writerows(rows)
save("rib-breathing.csv",["rib","state","alpha_deg_mean","alpha_sem","beta_deg_mean","beta_sem","source"],[(i+2,state,*r[j:j+4],"Wilson et al. CT Table 1; N=5; both sides pooled") for i,r in enumerate(rib) for state,j in [("FRC",0),("TLC",4)]])
pos=["standing","back_support","chair_90","anterior_support","stool","cross_legged"]
save("spine-segments.csv",["segment","position","mean_deg","sd_deg","source"],[(r[0],p,r[1+2*i],r[2+2*i],"Cho et al. 2015 Table 2; 30 healthy males") for r in segments for i,p in enumerate(pos)])
save("spinopelvic.csv",["parameter","position","unit","mean","sd","min","max","source"],[(r[0],p,"mm" if r[0]=="SVA" else "deg",*r[j:j+4],"Zhao et al. 2022 Table 2; N145; 51M 94F") for r in pelvis for p,j in [("standing",1),("sitting",5)]])
save("hip-centre-errors.csv",["method","input","mean_error_mm","sd_mm","source"],[(*r,"Fiorentino et al. 2016 PMID 26645080; DF reference") for r in hd])
save("shoulder-ac.csv",["rotation","mean_change_deg","arm_elevation","source"],[(*r,"rest to 90 degrees scapular-plane abduction","Teece et al. 2008 PMID 18434666") for r in ac])
# Tests are design fixtures, not anatomical models.
tests=[]
def check(id,cond,detail):
    tests.append({"id":id,"pass":bool(cond),"detail":detail})
check("Q01",len(rib)==8,"ribs 2..9 only")
check("Q02",all(math.isfinite(v) for row in rib for v in row),"reported numeric values")
delta=[(r[4]-r[0],r[6]-r[2]) for r in rib]
check("Q03",abs(delta[0][0]-14.3)<1e-8 and abs(delta[-1][0]-6)<1e-8,"signed alpha changes 14.3/6.0")
check("Q04",abs(delta[0][1]-13.7)<1e-8 and abs(delta[-1][1]-6.3)<1e-8,"signed beta changes 13.7/6.3")
check("Q05",len(set(round(x[0],3) for x in delta))>1,"rib-specific responses")
check("Q06",all(r[j+2]<=r[j]<=r[j+3] and r[j+1]>=0 for r in pelvis for j in (1,5)),"mean within measured min/max")
check("Q07",all(r[2*i+2]>=0 for r in segments for i in range(6)),"SD nonnegative")
pi=46.6;pt=11.8;ss=pi-pt; pt_next=28.4;ss_next=pi-pt_next
check("Q08",abs(pi-pt-ss)<1e-10 and abs(pi-pt_next-ss_next)<1e-10,"synthetic rigid pelvis: PI preserved")
check("Q09",abs((ss_next-ss)+(pt_next-pt))<1e-10,"synthetic complementary rotation")
check("Q10",abs(pelvis[0][1]-pelvis[1][1]-pelvis[2][1])<0.2 and abs(pelvis[0][5]-pelvis[1][5]-pelvis[2][5])<0.2,"published group means rounded; not individual tolerance")
def rot(v,d):
    t=math.radians(d)
    return np.array([[math.cos(t),-math.sin(t)],[math.sin(t),math.cos(t)]])@np.array(v)
chain=np.array([[0,0],[24,12],[56,29],[95,34],[130,16],[155,-5]],dtype=float)
r=chain@np.array([[math.cos(.3),math.sin(.3)],[-math.sin(.3),math.cos(.3)]])
check("Q11",np.allclose(np.linalg.norm(np.diff(chain,axis=0),axis=1),np.linalg.norm(np.diff(r,axis=0),axis=1)),"synthetic rib centreline rigid rotation: segment lengths conserved")
check("Q12",np.allclose(r[0],chain[0]),"synthetic costal pivot remains fixed")
check("Q13",abs(np.linalg.norm(rot([75,40],42)-rot([-75,42],42))-np.linalg.norm(np.array([75,40])-[-75,42]))<1e-9,"synthetic pelvis hip-centre interdistance conserved")
check("Q14",hd[0][2]<hd[1][2] and hd[4][2]<hd[1][2],"reported method comparison; not a model tolerance")
check("Q15",abs(sum(r[1] for r in segments)-44.5)<1e-8,"segmental sum differs from total standing mean 47.1; don't force equality (definitions)")
(P/"fixture-results.json").write_text(json.dumps({"scope":"data and synthetic rigid transforms only; no real body or game","passed":sum(t["pass"] for t in tests),"total":len(tests),"tests":tests},ensure_ascii=False,indent=2))
if not all(t["pass"] for t in tests): raise SystemExit("Fixture failure")
# original charts, not reproduction of paper figures
fonts=[x for x in font_manager.findSystemFonts() if ("NotoSansCJK" in x or "NotoSansJP" in x)]
if fonts:
    font_manager.fontManager.addfont(fonts[0]);plt.rcParams["font.family"]=font_manager.FontProperties(fname=fonts[0]).get_name()
plt.rcParams.update({"axes.spines.top":False,"axes.spines.right":False,"font.size":13})
C="#28689C";O="#D97C2F";G="#428D7E"
fig,axs=plt.subplots(2,1,figsize=(10,10),layout="constrained")
x=np.arange(2,10)
for i,(attr,title) in enumerate([(0,"肋骨の傾き α（ポンプハンドル角）"),(2,"肋骨面の傾き β（研究定義）")]):
    a=axs[i];a.errorbar(x,[r[attr] for r in rib],yerr=[r[attr+1] for r in rib],color=C,marker="o",capsize=3,label="FRC 安静呼気終末");a.errorbar(x,[r[attr+4] for r in rib],yerr=[r[attr+5] for r in rib],color=O,marker="s",capsize=3,label="TLC 最大吸気相当");a.axhline(0,c="#BAC2C9",lw=.8);a.set_title(title,loc="left",weight="bold");a.set(xlabel="肋骨番号",ylabel="角度（度）",xticks=x);a.grid(alpha=.18);a.legend(loc="best")
fig.suptitle("胸郭の呼吸変化｜肋骨ごとに異なる",fontsize=22,weight="bold")
fig.get_layout_engine().set(rect=(0,.045,1,.955))
fig.text(.02,.008,"実測参考：Wilson et al., CT 5名・両側平均、平均 ± SEM。通常の呼吸幅・LIVS造形値ではない。",fontsize=11)
fig.savefig(P/"rib-breathing.png",dpi=135,bbox_inches="tight",pad_inches=.25);plt.close(fig)
fig,axs=plt.subplots(2,1,figsize=(11,11),layout="constrained")
a=axs[0];keys=["PI","PT","SS","LL","TK"]; rows=[next(r for r in pelvis if r[0]==k) for k in keys];x=np.arange(len(keys));w=.34
a.bar(x-w/2,[r[1] for r in rows],w,yerr=[r[2] for r in rows],capsize=3,color=C,label="立位");a.bar(x+w/2,[r[5] for r in rows],w,yerr=[r[6] for r in rows],capsize=3,color=O,label="直立座位")
a.set_xticks(x,["PI 骨盤形状","PT 骨盤傾斜","SS 仙骨傾斜","LL 腰椎前弯","TK 胸椎後弯"]);a.set_ylabel("角度（度）");a.legend();a.set_title("姿勢と骨盤の関係：145名の平均 ± SD",loc="left",weight="bold");a.grid(axis="y",alpha=.18)
a=axs[1];x=np.arange(5)
for idx,label,col in [(0,"立位",C),(1,"背もたれ支持",G),(2,"90°椅子",O),(5,"あぐら","#805F9E")]:
    a.plot(x,[r[1+2*idx] for r in segments],marker="o",color=col,label=label)
a.set_xticks(x,[r[0] for r in segments]);a.axhline(0,c="#BAC2C9",lw=.8);a.grid(alpha=.18);a.set_ylabel("椎間角度（度）");a.set_title("腰椎は一つのヒンジではない：男性30名・各平均",loc="left",weight="bold");a.legend(ncol=2)
fig.suptitle("座り方で変わる腰と骨盤",fontsize=22,weight="bold")
fig.get_layout_engine().set(rect=(0,.045,1,.955))
fig.text(.02,.008,"出典：Zhao et al. 2022 表2／Cho et al. 2015 表2。別集団・別測定。個体固定値や合格許容差ではない。",fontsize=11)
fig.savefig(P/"spine-postures.png",dpi=135,bbox_inches="tight",pad_inches=.25);plt.close(fig)
print(json.dumps({"passed":sum(t["pass"] for t in tests),"total":len(tests)}))


# Shape data from Holcombe et al. 2017 Table A1 (aggregate; not a fitted LIVS model)
shapes=D["shapes"]
fields=["SX_mm","XPK_over_SX","YPK_over_SX","proximal_inner_deg","Bp","Bd","PH_deg","LS_deg","BH_deg"]
save("rib-shape-parameters.csv",["rib","n","parameter","mean","sd","source"],[(i+1,r[0],f,r[1+2*j],r[2+2*j],"Holcombe et al. 2017 Table A1; all adults pooled") for i,r in enumerate(shapes) for j,f in enumerate(fields)])
# SX is end separation, NOT curve length. This derived point multiplies aggregate means, not an observed individual mean.
landmarks=[(i+1,r[1],r[1]*r[3],r[1]*r[5]) for i,r in enumerate(shapes)]
save("rib-peak-design-reference.csv",["rib","end_separation_mm","peak_x_from_mean_ratio_mm","peak_y_from_mean_ratio_mm","status"],[(*r,"PRODUCT_OF_REPORTED_MEANS_NOT_INDIVIDUAL") for r in landmarks])
save("old-rib-comparison.csv",["individual","rib","old_candidate_arc_length_mm","reference_mean_end_separation_mm","comparison_status"],[(*r,shapes[int(r[1][3:5])-1][1],"DIFFERENT_METRIC_DO_NOT_SUBTRACT") for r in D["previous"]])
check("Q16",sum(r[0] for r in shapes)==20627,"rib counts equal reported total")
check("Q17",all(r[1]>0 and 0<r[3]<1 and r[5]>0 for r in shapes),"positive separation and interior peak")
check("Q18",len(shapes)==12 and len(D["previous"])==24,"all typical levels; previous M/F right proxy only")
check("Q19",landmarks[7][1]>landmarks[0][1] and landmarks[11][3]<landmarks[5][3],"distinct level proportions")
(P/"fixture-results.json").write_text(json.dumps({"scope":"data and synthetic rigid transforms only; no real body or game","passed":sum(t["pass"] for t in tests),"total":len(tests),"tests":tests},ensure_ascii=False,indent=2))
if not all(t["pass"] for t in tests): raise SystemExit("Fixture failure")
fig,axs=plt.subplots(3,1,figsize=(11,12),layout="constrained")
a=axs[0];x=np.arange(1,13);a.errorbar(x,[r[1] for r in shapes],yerr=[r[2] for r in shapes],marker="o",color=C,capsize=3);a.set(xticks=x,ylabel="端点間距離（mm）");a.set_title("肋骨の端点間距離（平均 ± SD） ※弧長ではない",loc="left",weight="bold");a.grid(alpha=.2)
a=axs[1];a.errorbar(x,[r[3] for r in shapes],yerr=[r[4] for r in shapes],marker="o",color=G,capsize=3,label="ピークX / 端点距離");a.errorbar(x,[r[5] for r in shapes],yerr=[r[6] for r in shapes],marker="s",color=O,capsize=3,label="ピークY / 端点距離");a.set(xticks=x,ylabel="正規化比");a.set_title("肋骨ごとに異なるピーク位置・幅（平均 ± SD）",loc="left",weight="bold");a.legend();a.grid(alpha=.2)
a=axs[2];for_col=[(0,C),(5,G),(11,O)]
for i,col in for_col:
    k,sx,px,py=landmarks[i];base_y=(i==11)*(-70)+(i==0)*65
    a.plot([0,sx],[base_y,base_y],color=col,alpha=.6,lw=2);a.scatter([0,px,sx],[base_y,base_y+py,base_y],color=col,s=48);a.plot([px,px],[base_y,base_y+py],c=col,ls=":");a.text(sx+6,base_y,f"第{k}肋骨",va="center",color=col)
a.set_aspect("equal");a.set_xlim(-8,267);a.set_ylim(-78,130);a.set_xlabel("局所X（mm）");a.set_yticks([]);a.set_title("平均比から作った設計用ランドマーク。曲線形状・骨端は未確定",loc="left",weight="bold");a.grid(axis="x",alpha=.2)
fig.suptitle("肋骨の寸法と形状を分ける｜全12レベル",fontsize=22,weight="bold");fig.get_layout_engine().set(rect=(0,.045,1,.955));fig.text(.02,.008,"出典：Holcombe et al. 2017 Table A1、1042人のCT、20627本。集計値は男女個体の採用寸法ではない。",fontsize=11);fig.savefig(P/"rib-shape.png",dpi=135,bbox_inches="tight",pad_inches=.25);plt.close(fig)
print(json.dumps({"passed":sum(t["pass"] for t in tests),"total":len(tests)}))

