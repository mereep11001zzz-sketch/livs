# LIVS V-L01 R01: original schematic, not anatomical mesh or measured skeleton.
from pathlib import Path
import csv, math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Ellipse, Polygon
from matplotlib.lines import Line2D
ROOT=Path(__file__).resolve().parent
FONT=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['svg.fonttype']='path'
BG='#f3f6f6'; NAVY='#173846'; TEAL='#008a87'; ORANGE='#da7738'; GREY='#99a9af'
# Design placeholders independently estimated from approved artwork front proportions, depth not observed.
# Coordinates mm, X subject right, Y anterior, Z up. Neither anatomical measurements nor accepted geometry.
people={
'M01':{'height':1800,'mid':{'TOP':(0,0,1800),'AO':(0,-12,1585),'C7':(0,-44,1450),'T12':(0,-63,1190),'L5S1':(0,-25,1015),'SAC':(0,-45,955),'STERN':(0,112,1360),'MAND':(0,65,1570)},
 'side':{'TM':(60,30,1614),'SC':(24,83,1446),'AC':(215,3,1430),'GH':(194,-3,1400),'EL':(254,2,1170),'WR':(315,13,906),'MC':(325,16,842),'TIP':(332,18,728),'ASIS':(110,65,1030),'HIP':(111,-5,925),'KNEE':(126,12,545),'ANK':(163,-4,100),'MTP':(164,142,38),'HEEL':(163,-72,12),'TOE':(164,196,16)},
 'rib':(177,116,1438,1210),'pelvis':(151,108,1064,885),'head':(99,108,1708,1800)},
'F01':{'height':1700,'mid':{'TOP':(0,0,1700),'AO':(0,-8,1490),'C7':(0,-32,1372),'T12':(0,-42,1130),'L5S1':(0,-17,968),'SAC':(0,-35,914),'STERN':(0,94,1285),'MAND':(0,57,1484)},
 'side':{'TM':(55,27,1524),'SC':(21,68,1355),'AC':(165,2,1330),'GH':(145,-3,1308),'EL':(200,3,1060),'WR':(241,12,860),'MC':(250,15,801),'TIP':(257,18,692),'ASIS':(122,70,980),'HIP':(102,-3,868),'KNEE':(108,11,499),'ANK':(138,-2,93),'MTP':(139,130,34),'HEEL':(138,-67,11),'TOE':(139,181,15)},
 'rib':(139,102,1350,1145),'pelvis':(157,104,1015,823),'head':(88,101,1615,1700)}
}
names={'TOP':'頭頂（体表）','AO':'環椎後頭関節の代表点','C7':'頸胸移行の参照点','T12':'胸腰移行の参照点','L5S1':'腰仙移行の参照点','SAC':'仙骨参照点','STERN':'胸骨参照点','MAND':'下顎先端参照点','TM':'顎関節','SC':'胸鎖関節','AC':'肩鎖関節','GH':'肩甲上腕関節','EL':'肘関節代表点','WR':'手関節代表点','MC':'中手部代表点','TIP':'中指先（体表）','ASIS':'上前腸骨棘（骨指標）','HIP':'股関節（大腿骨頭中心）','KNEE':'膝関節代表点','ANK':'足関節代表点','MTP':'中足趾節関節代表点','HEEL':'踵接地（体表）','TOE':'足趾先（体表）'}
joints={'AO','TM','SC','AC','GH','EL','WR','HIP','KNEE','ANK','MTP'}
def points(d):
    p=dict(d['mid'])
    for k,(x,y,z) in d['side'].items():
        for side,sign in [('R',1),('L',-1)]: p[k+'_'+side]=(sign*x,y,z)
    return p
def project(p,view):
    x,y,z=p
    return ((-x if view=='Front' else x if view=='Back' else -y if view=='Left' else y),z)
def draw(ax,d,view):
    p=points(d); front=view in ['Front','Back']; ax.set_facecolor('white')
    ax.set_xlim(-380,380);ax.set_ylim(-25,1850);ax.set_aspect('equal');ax.axis('off')
    for h in range(0,1801,200):
        ax.axhline(h,color='#e0e7e9',lw=.55,zorder=0)
        if view=='Front': ax.text(-370,h+12,str(h),fontsize=6.3,color=GREY,fontproperties=FONT)
    ax.axhline(0,color=NAVY,lw=1)
    ax.axhline(d['height'],color=TEAL,lw=1,ls='--')
    ax.axvline(0,color='#d8e4e4',lw=.75)
    def plot(q,**kw):
        xy=np.array([project(i,view) for i in q]);ax.plot(xy[:,0],xy[:,1],**kw)
    def link(a,b,width=3.0,delta=(0,0,0),far=False):
        q=np.array(p[a])+delta;r=np.array(p[b])+delta
        plot([q,r],color='#86969d' if far else NAVY,lw=width,solid_capstyle='round',alpha=.38 if far else .9,zorder=3)
        plot([q,r],color='#e8ddc6',lw=max(width-1.1,.6),solid_capstyle='round',alpha=.75,zorder=4)
    # cranial shell and jaw are schematic envelopes, not a skull mesh.
    hx,hy,cz,top=d['head']
    ax.add_patch(Ellipse((0,cz),(hx if front else hy)*2,(top-cz)*2,fc='#f2ebdc',ec=NAVY,lw=1,zorder=2))
    jaw=[(-hx*.75,15,cz-40),(-hx*.62,48,p['MAND'][2]+20),(0,65,p['MAND'][2]),(hx*.62,48,p['MAND'][2]+20),(hx*.75,15,cz-40)]
    if front: plot(jaw,color=NAVY,lw=1.2,zorder=3)
    else: plot([(0,-hy*.6,cz-55),(0,-20,p['MAND'][2]+22),(0,65,p['MAND'][2]),(0,hy*.7,cz-52)],color=NAVY,lw=1.2)
    sp=[p[k] for k in ['AO','C7','T12','L5S1','SAC']]
    plot(sp,color=NAVY,lw=6.0,solid_capstyle='round',zorder=2)
    plot(sp,color='#d5dfdb',lw=4.2,solid_capstyle='round',zorder=3)
    # Vertebra markers (7 cervical, 12 thoracic, 5 lumbar; representative distribution only)
    for a,b,n in zip(sp,sp[1:],(7,12,5,4)):
        for t in np.linspace(.04,.96,n):
            v=np.array(a)*(1-t)+np.array(b)*t
            u,z=project(v,view)
            ax.plot([u-11,u+11],[z,z],color=NAVY,lw=.55,zorder=5,alpha=.85)
    rw,rd,rt,rb=d['rib']
    for i in range(12):
        t=i/11; z=rt-(rt-rb)*t
        w=rw*(.52+.48*math.sin((t*.82+.12)*math.pi));dep=rd*(.65+.35*math.sin((t*.8+.1)*math.pi))
        if front:
            for sg in [-1,1]:
                q=[(sg*w*s,-40+dep*math.sin(s*math.pi),z-25*math.sin(s*math.pi)) for s in np.linspace(0,1,30)]
                # curve to outer ribs then return toward sternum; no assertion of accurate cartilage
                q=[(sg*w*math.sin(a),-45+dep*(1-math.cos(a))*.58,z-26*math.sin(a)-15*(1-math.cos(a))) for a in np.linspace(0,math.pi,50)]
                plot(q,color='#84979d',lw=.85,zorder=2)
        else:
            q=[(0,-55+dep*(1-math.cos(a))*.87,z-30*math.sin(a)-15*(1-math.cos(a))) for a in np.linspace(0,math.pi,45)]
            plot(q,color='#84979d',lw=.85,zorder=2)
    if view!='Back': plot([(0,rd*.95,rt-30),(0,rd*.95,rb+30)],color=NAVY,lw=2,zorder=3)
    pw,pd,pt,pb=d['pelvis']
    if front:
        for sg in [-1,1]:
            q=[(sg*x,y,z) for x,y,z in [(20,-42,pt-26),(pw*.72,-16,pt),(pw,10,pt-45),(pw*.83,33,pb+53),(pw*.37,54,pb),(0,75,pb+28),(20,-42,pt-26)]]
            xy=[project(i,view) for i in q];ax.add_patch(Polygon(xy,closed=True,fc='#f2ebdc',ec=NAVY,lw=1,zorder=2))
    else:
        q=[(0,y,z) for y,z in [(-pd*.8,pt-15),(-pd*.95,pt-70),(-pd*.45,pb+8),(pd*.65,pb+35),(pd*.93,pt-55),(pd*.55,pt),(-pd*.8,pt-15)]]
        ax.add_patch(Polygon([project(i,view) for i in q],closed=True,fc='#f2ebdc',ec=NAVY,lw=1,zorder=2))
    for side in ['L','R']:
        far=(view=='Left' and side=='R') or (view=='Right' and side=='L')
        def l(a,b,w=3,delta=(0,0,0)):link(a+'_'+side,b+'_'+side,w,delta,far)
        l('SC','AC',2.7); l('AC','GH',2.8);l('GH','EL',4.5)
        # radius/ulna, tibia/fibula drawn as separate schematic paths
        delta=(8,0,0) if front else (0,8,0)
        l('EL','WR',2.6,delta);l('EL','WR',2.6,tuple(-x for x in delta))
        l('WR','MC',3.5);l('MC','TIP',2.7)
        l('HIP','KNEE',5.2);l('KNEE','ANK',3.6,delta);l('KNEE','ANK',2.1,tuple(-x for x in delta))
        l('ANK','HEEL',3.3);l('ANK','MTP',3.3);l('MTP','TOE',2.6)
        if front:
            s=1 if side=='R' else -1
            if view=='Back':
                q=[(s*rw*.44,-80,rt-25),(s*rw*.96,-50,rt-36),(s*rw*.65,-65,rb+78),(s*rw*.44,-80,rt-25)]
                plot(q,color=NAVY,lw=1.4,zorder=4)
        if not far:
            for k in ['GH','EL','WR','HIP','KNEE','ANK','MTP','SC','AC','TM']:
                u,z=project(p[k+'_'+side],view);ax.scatter(u,z,s=13,fc=ORANGE,ec='white',lw=.35,zorder=8)
        if front and side=='L':
            for i,k in enumerate(['GH','EL','WR','HIP','KNEE','ANK','MTP'],1):
                u,z=project(p[k+'_'+side],view);sg=1 if view=='Front' else -1
                # place outside near the edge with short colored leader
                dx=sg*(25 if k not in ('WR','EL') else 20);zz=z+(18 if k=='MTP' else 0)
                ax.annotate(str(i),(u,z),(u+dx,zz),fontsize=7,color=TEAL,ha='left' if dx>0 else 'right',va='center',arrowprops={'arrowstyle':'-','color':TEAL,'lw':.5})
    for k in ['AO','C7','T12','L5S1']:
        u,z=project(p[k],view);ax.scatter(u,z,s=10,fc=ORANGE,ec='white',lw=.3,zorder=7)
    lbl={'Front':'正面（右が本人左）','Left':'本人の左側面','Right':'本人の右側面','Back':'背面（右が本人右）'}[view]
    ax.set_title(lbl,fontproperties=FONT,fontsize=10,color=NAVY,pad=5)

with (ROOT/'joint-centers.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['individual','landmark_id','name_ja','x_mm','y_mm','z_mm','status','basis','pose'])
    for key,d in people.items():
        for k,xyz in points(d).items():
            stem=k.rsplit('_',1)[0] if k.endswith(('_R','_L')) else k
            status='HEIGHT_APPROVED_ONLY' if k=='TOP' else 'PROVISIONAL_NOT_MEASURED'
            w.writerow([key,k,names[stem],*xyz,status,'HM01 height; x/y provisional' if k=='TOP' else 'original concept visual estimate + schematic depth; not measured','natural standing schematic'])
with (ROOT/'segment-dimensions.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['individual','segment_id','endpoint_a','endpoint_b','distance_mm','definition','status'])
    for key,d in people.items():
        p=points(d)
        for s in ['R','L']:
            for n,a,b in [('upper_arm','GH','EL'),('forearm','EL','WR'),('hand','WR','TIP'),('thigh','HIP','KNEE'),('shank','KNEE','ANK'),('foot','HEEL','TOE')]:
                a,b=a+'_'+s,b+'_'+s;w.writerow([key,n+'_'+s,a,b,round(math.dist(p[a],p[b]),1),'3D distance between candidate reference points, not actual bone length or skin measure','PROVISIONAL_NOT_MEASURED'])
        for n,k in [('shoulder_center_span','GH'),('hip_center_span','HIP'),('acromion_proxy_span','AC')]:
            a,b=k+'_R',k+'_L';w.writerow([key,n,a,b,round(math.dist(p[a],p[b]),1),'paired reference distance; AC is joint not acromion skin measurement','PROVISIONAL_NOT_MEASURED'])
        for a,b in [('AO','C7'),('C7','T12'),('T12','L5S1')]:
            w.writerow([key,a+'_'+b,a,b,round(math.dist(p[a],p[b]),1),'straight chord only, not curved spine length','PROVISIONAL_NOT_MEASURED'])
for key,d in people.items():
    fig=plt.figure(figsize=(12,8.3),facecolor=BG)
    fig.text(.045,.948,'LIVS  /  V-L01  骨格・関節中心 R01',fontproperties=FONT,fontsize=19,color=NAVY,weight='bold')
    fig.text(.045,.91,('男性' if key=='M01' else '女性')+f'  {key}   基準身長 {d["height"]} mm  |  自然立位の位置模式図',fontproperties=FONT,fontsize=12,color=TEAL)
    fig.text(.045,.875,'原画を参考にした暫定座標。骨の形状・奥行き・関節位置は未計測。医学資料の実測図ではない。',fontproperties=FONT,fontsize=9,color=NAVY)
    for i,v in enumerate(['Front','Left','Right','Back']):
        ax=fig.add_axes([.04+i*.238,.18,.235,.64]);draw(ax,d,v)
    fig.text(.045,.13,'●',fontproperties=FONT,fontsize=9,color=ORANGE)
    fig.text(.061,.13,'橙：関節の代表点　　薄茶：骨の経路・輪郭の模式　　横線：200 mm間隔',fontproperties=FONT,fontsize=9,color=NAVY)
    fig.text(.045,.095,'1 肩甲上腕　2 肘　3 手首　4 股　5 膝　6 足首　7 足趾　｜　肩鎖・胸鎖・顎・脊椎の点も別管理',fontproperties=FONT,fontsize=9,color=NAVY)
    fig.text(.045,.055,'同じ暫定座標から四方向へ投影。左右を別ID化。手指・足趾各骨節、骨端の形状、回転軸・可動域は後続詳細図で検証。',fontproperties=FONT,fontsize=8.4,color='#526f79')
    fig.savefig(ROOT/f'{key}-skeleton-map-r01.png',dpi=160,facecolor=BG)
    fig.savefig(ROOT/f'{key}-skeleton-map-r01.svg',facecolor=BG)
    plt.close(fig)
