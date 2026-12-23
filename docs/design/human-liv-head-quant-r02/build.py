import csv,json,math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle,Ellipse
P=Path(__file__).resolve().parent
d=json.loads((P/"source-data.json").read_text())
def save(n,h,r):
 with (P/n).open("w",encoding="utf-8",newline="") as f:
  w=csv.writer(f);w.writerow(h);w.writerows(r)
save("eye-orbit-ct.csv",["measure","median_source_mm","sd_mm","min_mm","max_mm","status"],[(*r,"SOURCE_TABLE_1_CHECK_DEFINITIONS") for r in d["eye"]])
save("eye-orbit-ko.csv",["measure","sex","mean_mm","sd_mm"],[(r[0],sex,*r[i:i+2]) for r in d["ko"] for sex,i in [("M",1),("F",3)]])
save("jaw-kinematics.csv",["measure","direction","task","unit","mean","sd"],[(r[0],r[1],task,"deg" if r[0]=="rotation" else "mm",*r[i:i+2]) for r in d["jaw"] for task,i in [("open_close",2),("protrusion",4),("left_gliding",6)]])
save("nasal-csa.csv",["region","observed_condition","mean_cm2","sd_cm2","observed_cavities"],[(r[0],state,*r[i:i+3]) for r in d["nose"] for state,i in [("before",1),("after",4)]])
earkeys=["first_bend_area","entrance_area","annulus_area","annulus_to_bend","canal_length","entrance_to_bend"]
save("ear-canal.csv",["age_group","subjects_group","parameter","unit","mean","ci95_low","ci95_high"],[(r[0],r[1],k,"mm2" if j<3 else "mm",*r[2+3*j:5+3*j]) for r in d["ear"] for j,k in enumerate(earkeys)])
save("cochlea.csv",["measure","unit","side","mean","sd"],[(r[0],r[1],side,*r[i:i+2]) for r in d["cochlea"] for side,i in [("L",2),("R",4)]])
save("voluntary-blink.csv",["measure","unit","mean","sem"],d["blink"])
save("ossicle-distances.csv",["landmark_pair","mean_mm","sd","min","max","status"],[(*r,"SOURCE_VALUE_CONFLICT_CHECK" if r[0]=="F1F3" else "REFERENCE_ONLY") for r in d["oss"]])
# Explicit synthetic geometry: right/left paired ellipsoid centers, no head surface copied.
# Axis X=anatomical right, Y=front, Z=up. The centroids are artificial.
centers={"RIGHT":[32,0,0],"LEFT":[-32,0,0]}
radii={"RIGHT":[12.078,11.711,11.8995],"LEFT":[12.162,11.781,11.876]}
# Cross section of ellipsoid at fixed coordinate normal axis; same analytic 3D used each time.
def section(c,r,axis,plane):
 rest=[i for i in range(3) if i!=axis]
 factor=1-((plane-c[axis])/r[axis])**2
 if factor<=0:return None
 return [c[i] for i in rest], [r[i]*math.sqrt(factor) for i in rest]
planes=[("median_sagittal",0,0),("right_parasagittal",0,32),("left_parasagittal",0,-32),("coronal_eye",1,0),("horizontal_eye",2,0),("coronal_far",1,16)]
sections=[]
for name,axis,v in planes:
 for k,c in centers.items():
  ss=section(c,radii[k],axis,v)
  sections.append({"plane":name,"normal_axis":"XYZ"[axis],"offset_mm":v,"structure":k,"intersects":ss is not None,"center_in_plane_mm":None if not ss else ss[0],"semiaxes_mm":None if not ss else ss[1],"status":"SYNTHETIC"})
(P/"section-fixture.json").write_text(json.dumps({"coordinates":"X right; Y anterior; Z superior","centres_mm":centers,"semiaxes_mm":radii,"sections":sections},indent=2))
def rot(deg):
 t=math.radians(deg);return np.array([[math.cos(t),-math.sin(t)],[math.sin(t),math.cos(t)]])
# Artificial condyle/ramus/chin/incisor points only. Rigid rotation vs displacement+rotation.
base=np.array([[0,0],[5,-43],[40,-50],[85,-35]])
q=np.linspace(0,1,51)
states={}
for task,shift in [("hinge",[0,0]),("coupled",[14.3,-3.5])]:
 states[task]=[base@rot(-27.4*t).T+np.array(shift)*t for t in q]
save("jaw-fixture-trajectory.csv",["mode","phase","condyle_y_mm","condyle_z_mm","incisor_y_mm","incisor_z_mm","status"],[(task,t,*state[0],*state[-1],"SYNTHETIC_NOT_MEASURED_PATH") for task,rs in states.items() for t,state in zip(q,rs)])
tests=[]
def check(k,v,notes): tests.append({"id":k,"pass":bool(v),"note":notes})
check("S01",len(d["jaw"])==12,"36 aggregate results")
check("S02",len(d["eye"])==16 and len(d["ko"])==6,"16+12 separate definitions")
check("S03",all(section(c,radii[k],0,0) is None for k,c in centers.items()),"median plane excludes lateral eyes")
check("S04",section(centers["RIGHT"],radii["RIGHT"],0,32) is not None and section(centers["LEFT"],radii["LEFT"],0,32) is None,"right parasagittal includes only right globe")
check("S05",section(centers["LEFT"],radii["LEFT"],0,-32) is not None and section(centers["RIGHT"],radii["RIGHT"],0,-32) is None,"left counterpart independent")
check("S06",all(section(c,radii[k],1,0) is not None for k,c in centers.items()),"coronal eye plane includes both")
check("S07",all(section(c,radii[k],1,16) is None for k,c in centers.items()),"far anterior plane excludes both")
check("S08",all(np.allclose(np.linalg.norm(np.diff(base,axis=0),axis=1),np.linalg.norm(np.diff(st,axis=0),axis=1)) for rs in states.values() for st in rs),"synthetic mandible point distances invariant")
check("S09",np.allclose(states["hinge"][-1][0],[0,0]) and np.allclose(states["coupled"][-1][0],[14.3,-3.5]),"hinge versus translation distinct")
check("S10",np.linalg.norm(states["hinge"][-1][-1]-states["coupled"][-1][-1])>14,"incisor paths not identical")
check("S11",all(r[4]>r[1] for r in d["nose"]),"reported nasal CSA means (not paired individual)")
check("S12",all(r[j+1]<=r[j]<=r[j+2] for r in d["ear"] for j in range(2,20,3)),"all canal mean values in reported CI")
check("S13",abs(d["ear"][0][11]+d["ear"][0][17]-d["ear"][0][14])<.01,"all group canal length aggregate split")
check("S14",all(r[2]>0 and r[4]>0 for r in d["cochlea"]),"cochlear quantities positive")
check("S15",abs(math.pi*1.31*1.06/4-1.1)<.03,"ellipse from left aggregate means approximately 1.09 mm²")
check("S16",299+273==572,"97% recovery phase+remainder equals reported aggregate")
check("S17",243>157 and 134>26,"closing faster than opening, voluntary study")
check("S18",abs(23.16/40.7-.5691)<.0006 and abs(16.83/36.76-.4579)<.0006,"reported lens relative orbit coordinates")
(P/"fixture-results.json").write_text(json.dumps({"scope":"reference data and synthetic analytic sections and rigid point transforms; not production anatomy or game","passed":sum(t["pass"] for t in tests),"total":len(tests),"tests":tests},ensure_ascii=False,indent=2))
if not all(t["pass"] for t in tests):raise SystemExit("test failure")
fonts=[x for x in font_manager.findSystemFonts() if "NotoSansCJK" in x]
if fonts:font_manager.fontManager.addfont(fonts[0]);plt.rcParams["font.family"]=font_manager.FontProperties(fname=fonts[0]).get_name()
plt.rcParams.update({"axes.spines.top":False,"axes.spines.right":False,"font.size":13})
blue="#28689C";orange="#D97C2F";green="#428D7E"
fig,axs=plt.subplots(2,2,figsize=(12,9),layout="constrained")
for a,(nm,axis,v) in zip(axs.ravel(),[planes[0],planes[1],planes[3],planes[4]]):
 rest=[i for i in range(3) if i!=axis]
 for k,c in centers.items():
  ss=section(c,radii[k],axis,v)
  if ss:a.add_patch(Ellipse(ss[0],2*ss[1][0],2*ss[1][1],facecolor=blue if k=="RIGHT" else orange,alpha=.55,edgecolor="#173443",lw=2));a.text(*ss[0],"R" if k=="RIGHT" else "L",ha="center",va="center",weight="bold",fontsize=15)
 if nm=="median_sagittal":a.text(0,0,"眼球とは交差しない",ha="center",va="center",color="#A14836",weight="bold")
 labs={"median_sagittal":"正中矢状 X=0","right_parasagittal":"右傍矢状 X=32","coronal_eye":"冠状 Y=0","horizontal_eye":"水平 Z=0"}
 a.set(title=labs[nm],xlabel="XYZ"[rest[0]]+" (mm)",ylabel="XYZ"[rest[1]]+" (mm)",xlim=(-50,50) if rest[0]==0 else (-24,24),ylim=(-24,24));a.set_aspect("equal");a.grid(alpha=.15)
fig.suptitle("同一3Dからの断面検査：正中断面に眼球を混ぜない",weight="bold",fontsize=21);fig.get_layout_engine().set(rect=(0,.05,1,.96));fig.text(.02,.009,"寸法にCT集計値を参考使用した人工楕円体。位置は仮設定。ヒトリヴの採用3D・眼窩形状ではない。",fontsize=11);fig.savefig(P/"eye-section-fixture.png",dpi=140,bbox_inches="tight");plt.close(fig)
fig,axs=plt.subplots(1,2,figsize=(13,6),layout="constrained")
for a,task,title,col in zip(axs,["hinge","coupled"],["固定ヒンジのみ（不合格例）","回転＋並進（検査用の例）"],[orange,blue]):
 rs=states[task];a.plot(base[:,0],base[:,1],color="#929FA5",marker="o",label="閉口時の仮点")
 for i in [0,25,50]:
  st=rs[i];a.plot(st[:,0],st[:,1],color=col,alpha=.35 if i<50 else 1,marker="o")
 a.plot([st[-1,0] for st in rs],[st[-1,1] for st in rs],c=green,ls="--",label="切歯点の移動")
 a.plot([st[0,0] for st in rs],[st[0,1] for st in rs],c="#8034A0",lw=2,label="顆頭点の移動")
 a.set(title=title,xlabel="Y 前方 (mm)",ylabel="Z 上方 (mm)",xlim=(-26,100),ylim=(-93,10));a.set_aspect("equal");a.grid(alpha=.2);a.legend(loc="lower left",fontsize=10)
fig.suptitle("顎は一つの剛体。顆頭は動く",fontsize=22,weight="bold");fig.get_layout_engine().set(rect=(0,.075,1,.90));fig.text(.025,.01,"人工点の比較。Chen et al. 2021 表1の平均角・移動を参考にした線形補間。実測軌道や関節形状ではない。",fontsize=11);fig.savefig(P/"jaw-motion-fixture.png",dpi=140,bbox_inches="tight");plt.close(fig)
fig,axs=plt.subplots(2,1,figsize=(10,9),layout="constrained")
a=axs[0]; x=np.arange(3);a.bar(x-.18,[r[1]*100 for r in d["nose"]],.34,yerr=[r[2]*100 for r in d["nose"]],capsize=3,color=blue,label="基準測定");a.bar(x+.18,[r[4]*100 for r in d["nose"]],.34,yerr=[r[5]*100 for r in d["nose"]],capsize=3,color=orange,label="比較条件（血管収縮後）");a.set_xticks(x,["鼻弁","鼻甲介 前方","鼻甲介 後方"]);a.set_ylabel("断面積 mm²");a.set_title("鼻腔：外観が同じでも内部の断面を別に持つ",loc="left",weight="bold");a.legend();a.grid(axis="y",alpha=.2)
a=axs[1];xs=np.arange(3);w=.23
for i,(r,col) in enumerate(zip(d["ear"][1:],[blue,green,orange])):
 vals=[r[j] for j in [5,2,8]];lo=[r[j]-r[j+1] for j in [5,2,8]];hi=[r[j+2]-r[j] for j in [5,2,8]]
 a.errorbar(xs+(i-1)*w,vals,yerr=[lo,hi],marker="o",capsize=4,color=col,label=r[0]+"歳",ls="none")
a.set_xticks(xs,["入口","最初の曲がり","鼓膜輪"]);a.set_ylabel("断面積 mm²");a.set_title("外耳道：年齢群・位置ごとの面積（95% CI）",loc="left",weight="bold");a.legend();a.grid(alpha=.2)
fig.suptitle("鼻と耳｜内部の通路は一様な筒ではない",fontsize=21,weight="bold");fig.get_layout_engine().set(rect=(0,.045,1,.96));fig.text(.02,.009,"Gomes et al. 2008 (平均±SD)・Balouch et al. 2023 (平均と95%CI)。別集団、実物の採用寸法ではない。",fontsize=10);fig.savefig(P/"nose-ear-reference.png",dpi=140,bbox_inches="tight");plt.close(fig)
print({"passed":sum(t["pass"] for t in tests),"total":len(tests)})

# Average-based synthetic aperture path for visual inspection, not digitized data.
knots=np.array([0,76,134,299,572],dtype=float);aper=np.array([1,0,0,.97,1])
def phase_value(t):
 i=min(3,np.searchsorted(knots,t,side="right")-1);i=max(0,i)
 u=max(0,min(1,(t-knots[i])/(knots[i+1]-knots[i])))
 smooth=u*u*(3-2*u)
 return aper[i]+(aper[i+1]-aper[i])*smooth
time=np.arange(0,573)
values=np.array([phase_value(t) for t in time]);save("blink-fixture.csv",["ms","normalized_palpebral_aperture","status"],[(int(t),v,"SYNTHETIC_FROM_GROUP_PHASE_MEANS") for t,v in zip(time,values)])
check("S19",76+58+438==572 and 299-76-58==165,"published group means and inferred early opening duration")
check("S20",np.max(values)<=1 and np.min(values)>=0 and np.allclose(values[76:135],0) and abs(values[299]-.97)<1e-9,"synthetic closure, 97% recovery and finite bounds")
(P/"fixture-results.json").write_text(json.dumps({"scope":"reference data and synthetic analytic sections, rigid transforms and aperture curve; no actual anatomy or game","passed":sum(t["pass"] for t in tests),"total":len(tests),"tests":tests},ensure_ascii=False,indent=2))
if not all(t["pass"] for t in tests):raise SystemExit("test failure")
fig,a=plt.subplots(figsize=(11,5.5),layout="constrained")
a.plot(time,values*100,color=blue,lw=3)
for lo,hi,lab,col in zip(knots[:-1],knots[1:],["閉じる","閉鎖","早い開き","ゆっくり回復"],["#E7EEF5","#E6DAD4","#DCECE7","#EEF0F4"]):
 a.axvspan(lo,hi,color=col,zorder=-2);a.text((lo+hi)/2,106,lab,ha="center",fontsize=11)
a.scatter(knots,aper*100,color=orange,zorder=3);a.set(xlabel="経過時間 (ms)",ylabel="上下瞼の開口率 (%)",ylim=(-5,115),xlim=(0,580));a.grid(alpha=.2)
a.set_title("まばたきの4段階｜集計時間から作った検査用曲線",loc="left",fontsize=19,weight="bold",pad=14)
fig.get_layout_engine().set(rect=(0,.075,1,.95));fig.text(.02,.01,"Kwon et al. 2013：25名の随意瞬目。実測曲線ではなく補間例。自然瞬目の速度や個体の瞼形状を固定しない。",fontsize=11)
fig.savefig(P/"blink-phase-fixture.png",dpi=140,bbox_inches="tight");plt.close(fig)
print("all tests",sum(t["pass"] for t in tests),len(tests))
