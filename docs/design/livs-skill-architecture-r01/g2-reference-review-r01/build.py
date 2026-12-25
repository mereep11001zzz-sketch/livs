import csv, math, os
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse, FancyBboxPatch
from matplotlib.font_manager import FontProperties
import numpy as np

OUT = Path(__file__).parent
R = FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
B = FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc")
BG, INK, SUB, LINE, PANEL = "#f5f3ee", "#20323b", "#53646a", "#c9d2ce", "#ffffff"
MUS, FAT, BONE, OTHER, BLUE = "#507e82", "#d6a04b", "#a3afb0", "#cbbbc9", "#355c81"
names = ["P0", "P1", "P2", "P3"]
titles = ["基準", "組成差", "脂肪の分布差", "脚節の比率差"]
effects = ["基準の形・身体能力", "筋＋5kg／脂肪−5kg", "中央→両脚へ脂肪5kg", "膝位置＋40mm"]
mus = np.array([30,35,30,30]); fat = np.array([20,15,20,20])
fg = np.array([[11,3,6],[7,2,6],[6,3,11],[11,3,6]])
mg = np.array([[11,5,14],[12,5,18],[11,5,14],[11,5,14]])
vols = mus/1040*1000+fat/920*1000+7.4/1500*1000+12.6
thigh = np.array([.43,.43,.43,.39]); shank = np.array([.43,.43,.43,.47])
def txt(fig,x,y,s,fs=15,b=False,c=INK,ha="left"):
    fig.text(x,y,s,fontsize=fs,fontproperties=B if b else R,color=c,ha=ha,va="center")
def box(ax,x,y,w,h,color,ec="none",lw=1):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=color,edgecolor=ec,lw=lw))
def canvas():
    f=plt.figure(figsize=(13.5,12),facecolor=BG)
    ax=f.add_axes([0,0,1,1]); ax.set_xlim(0,1);ax.set_ylim(0,1);ax.axis("off")
    return f,ax
def save(f,name):
    f.savefig(OUT/(name+".png"),dpi=150,facecolor=BG)
    f.savefig(OUT/(name+".svg"),facecolor=BG,metadata={"Date":None})
    plt.close(f)
# First sheet: frozen data, no model silhouettes.
f,a=canvas()
txt(f,.045,.96,"LIVS   /   G2 入力比較 01",15,True,BLUE)
txt(f,.045,.923,"同じ身長・体重でも、身体は違う。",29,True)
txt(f,.045,.886,"4種類とも 180 cm / 70 kg   ｜   人工設計値・実人体の測定値ではない",15,False,SUB)
for x,c,s in [(.05,MUS,"筋組織"),(.25,FAT,"脂肪組織"),(.45,BONE,"骨相当"),(.65,OTHER,"その他")]:
    box(a,x,.848,.018,.018,c);txt(f,x+.026,.857,s,13)
txt(f,.045,.814,"比較する個体",14,True)
txt(f,.32,.814,"全身の組成（kg）",14,True)
txt(f,.73,.814,"脂肪分布（kg）",14,True)
txt(f,.73,.790,"中央 / 両腕 / 両脚",11,False,SUB)
for i,y in enumerate([.735,.615,.495,.375]):
    a.add_patch(FancyBboxPatch((.035,y-.047),.93,.102,boxstyle="round,pad=.008,rounding_size=.014",facecolor=PANEL,edgecolor=LINE,lw=.7))
    txt(f,.050,y+.023,names[i],20,True,BLUE)
    txt(f,.13,y+.026,titles[i],17,True)
    txt(f,.05,y-.010,effects[i],13,False,SUB)
    x=.32; w=.37; total=[mus[i],fat[i],7.4,12.6]
    for j,(kg,c) in enumerate(zip(total,[MUS,FAT,BONE,OTHER])):
        ww=w*kg/70;box(a,x,y+.015,ww,.027,c)
        txt(f,x+ww/2,y+.029,f"{kg:g}",12,True,"white" if j==0 else INK,"center")
        x+=ww
    txt(f,.32,y-.012,f"総組織体積 {vols[i]:.3f} L",12,False,SUB)
    x=.73; colors=["#b47d35","#dcb571","#8aabb1"]
    scale=.215/20
    for j,(kg,c) in enumerate(zip(fg[i],colors)):
        ww=scale*kg
        box(a,x,y+.015,ww,.027,c)
        txt(f,x+ww/2,y+.028,f"{kg:g}",11,True,"white" if j==0 else INK,"center")
        x+=ww
    txt(f,.73,y-.012,f"脂肪 合計 {fat[i]:g} kg",11,False,SUB)
# same leg length, different knee
txt(f,.045,.282,"P3：同じ脚長でも膝の位置は変わる",19,True)
txt(f,.045,.249,"股関節高 950 mm・足首高 90 mm は固定。中央の区切りが膝関節。",12,False,SUB)
for i,y in [(0,.198),(3,.142)]:
    txt(f,.05,y+.016,names[i],17,True,BLUE)
    x=.15; w=.70; w1=w*thigh[i]/(thigh[i]+shank[i]); w2=w-w1
    box(a,x,y,w1,.032,MUS);box(a,x+w1,y,w2,.032,"#97b9be")
    txt(f,x+w1/2,y+.016,f"大腿 {int(round(thigh[i]*1000))} mm",13,True,"white","center")
    txt(f,x+w1+w2/2,y+.016,f"下腿 {int(round(shank[i]*1000))} mm",13,True,INK,"center")
    txt(f,.865,y+.016,f"膝 {520 if i==0 else 560} mm高",12,True,INK)
txt(f,.045,.075,"要点：P2は筋量と脂肪総量を固定して分布だけ変更。P3は組成不変。",14,True)
txt(f,.045,.043,"出典：統合設計 §9・§16・§17   /   体表・骨格の自然さ、実メッシュ、動作は未検証。",10,False,SUB)
save(f,"LIVS-G2-01-inputs")
# Second sheet: section geometry, actual values under design formula.
regions={
 "腹腰":(3,4,.4,1.6,.18,.050,.047,1.25,"central"),
 "大腿（片側）":(4.5,2.1,.65,.85,.43,.022,.011,1.05,"legs"),
 "下腿（片側）":(2.25,.70,.55,.70,.43,.011,.0035,1.05,"legs")
}
rows=[]
for label,(m0,f0,b,o,L0,a0,a1,r,group) in regions.items():
    for i,case in enumerate(names):
        if group=="central":
            m=m0*(mg[i,0]-.5)/10.5; ft=f0*(fg[i,0]-.5)/10.5; L=L0
        else:
            m=m0*mg[i,2]/14; ft=f0*fg[i,2]/6
            L=(thigh[i] if label.startswith("大腿") else shank[i])
        V=m/1040+ft/920+b/1500+o/1000
        am=(4*V/L-a0-a1)/2
        w=math.sqrt(4*am*r/math.pi); depth=math.sqrt(4*am/(r*math.pi))
        rows.append(dict(region=label,case=case,muscle_kg=m,fat_kg=ft,bone_kg=b,other_kg=o,volume_l=V*1000,length_m=L,mid_area_m2=am,width_mm=w*1000,depth_mm=depth*1000))
with (OUT/"G2-section-values.csv").open("w",encoding="utf-8",newline="") as fh:
    wr=csv.DictWriter(fh,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)
f,a=canvas()
txt(f,.045,.960,"LIVS   /   G2 入力比較 02",15,True,BLUE)
txt(f,.045,.922,"同じ生成規則で断面・骨節長を変える。",26,True)
txt(f,.045,.884,"中央断面の解析上の楕円。全図を同縮尺で表示  ｜  造形結果ではない",14,False,SUB)
xs=[.27,.47,.67,.87]
for i,x in enumerate(xs):
    txt(f,x,.830,names[i],18,True,BLUE,"center")
    txt(f,x,.804,titles[i],13,False,SUB,"center")
ys=[.685,.475,.265]
# each chart axes uses consistent physical scale, independent positions; clear same scale marker
for j,(label,y) in enumerate(zip(regions,ys)):
    a.add_patch(FancyBboxPatch((.035,y-.09),.93,.18,boxstyle="round,pad=.008,rounding_size=.012",facecolor=PANEL,edgecolor=LINE,lw=.7))
    txt(f,.05,y+.045,label,17,True)
    txt(f,.05,y+.012,"中央断面",11,False,SUB)
    txt(f,.05,y-.017,"横幅 × 前後厚",11,False,SUB)
    txt(f,.05,y-.044,"同縮尺（mm）",10,False,SUB)
    for i,x in enumerate(xs):
        row=rows[j*4+i]
        # physical scaling in display inches: identical mm scale horizontally and vertically.
        # 0.065 normalized width per .2m, physical axes 13.5:12 ratio.
        fac=.00038
        ww=row["width_mm"]*fac
        hh=row["depth_mm"]*fac*13.5/12
        if i:
            base=rows[j*4]
            a.add_patch(Ellipse((x,y+.007),base["width_mm"]*fac,base["depth_mm"]*fac*13.5/12,fill=False,edgecolor="#7f8d90",lw=1.35,ls="--"))
        a.add_patch(Ellipse((x,y+.007),ww,hh,facecolor=["#a8bbc0","#649294","#d9aa65","#acc3d3"][i],edgecolor=BLUE,lw=1.15,alpha=.88))
        if i:
            base=rows[j*4]
            a.add_patch(Ellipse((x,y+.007),base["width_mm"]*fac,base["depth_mm"]*fac*13.5/12,fill=False,edgecolor="#48565a",lw=1.0,ls="--"))
        txt(f,x,y-.066,f"{row['width_mm']:.1f} × {row['depth_mm']:.1f}",11,True,INK,"center")
# scale bar mapping actual width
x=.05;y=.118;length=100*.00038
a.plot([x,x+length],[y,y],c=INK,lw=1.8);a.plot([x,x],[y-.004,y+.004],c=INK,lw=1);a.plot([x+length,x+length],[y-.004,y+.004],c=INK,lw=1)
txt(f,x+length+.009,y,"100 mm",11,False,SUB)
txt(f,.32,y,"破線＝P0の断面を重ねた比較",12,False,SUB)
txt(f,.045,.075,"P2：腹腰幅217.0 mm、大腿幅197.1 mm。大腿中心間200 mm → 間隔約2.9 mm。",13,True)
txt(f,.045,.044,"過度なくびれ・脚の交差は要検証。実形状の接続と体積を確認する。実人体の輪郭ではない。",11,False,SUB)
save(f,"LIVS-G2-02-sections")
print("Rendered", [p.name for p in OUT.glob("LIVS*")])
