"""各試案の実交点の線を同一軸で比較。CSVは両側、図は本人右。"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

HEAD=('R07','HA','HB','HC','HD')
BODY=('R07','PA','PB','PC')
COLORS={'R07':'#162839','HA':'#ce5b29','HB':'#9948a7','HC':'#6984c2','HD':'#007968',
        'PA':'#ce5b29','PB':'#9948a7','PC':'#007968'}
FIRST=(
    ('face','face12',1677.,1727.,3,'H02　目頭の内側から前額へ','高さ Z','前端 Y'),
    ('face','slice1698',0.,34.,2,'H02　眉間の下の横断','正中からの幅 |X|','前端 Y'),
    ('face','slice1649',5.,40.,2,'H04　鼻翼と頬の横断','正中からの幅 |X|','前端 Y'),
    ('face','slice1663',14.,56.,3,'H03　頬骨と目の下','正中からの幅 |X|','前端 Y'),
    ('face','slice1636',0.,40.,3,'H04・H05　人中の上端と頬','正中からの幅 |X|','前端 Y'),
    ('face','slice1614',0.,40.,3,'H05　口の中央から口角へ','正中からの幅 |X|','前端 Y'),
    ('face','jaw0',-23.,39.,4,'H05・N01　喉元から顎底へ','前上方 U / √2','前下方 D / √2'),
    ('face','jaw26',-23.,39.,4,'H05・N01　正中から26 mm 外側','前上方 U / √2','前下方 D / √2'),
)
SECOND=(
    ('pose1','cap',1180.,1398.,10,'U01　肩から上腕の外形','高さ Z','外端 |X|'),
    ('pose2','capA',1245.,1399.,10,'U01　腕を開いた外形','高さ Z','外端 |X|'),
    ('pose1','arm_ant_mid',1050.,1230.,10,'U02　肘窩から上腕へ','高さ Z','前端 Y'),
    ('pose1','arm_post_mid',1050.,1230.,10,'U02　肘頭から上腕へ','高さ Z','後端 Y'),
    ('pose1','leg_ant_mid',422.,622.,10,'L01　膝蓋骨から脛へ','高さ Z','前端 Y'),
    ('pose1','leg_post_inner',198.,516.,14,'L02　腓腹筋 内寄り','高さ Z','後端 Y'),
    ('pose1','leg_post_outer',198.,516.,14,'L02　腓腹筋 外寄り','高さ Z','後端 Y'),
    ('pose1','core_ant71',1100.,1400.,14,'T01・T02　胸下から腹部へ','高さ Z','前端 Y'),
)


def data(root,code,file,part,side,lo,hi):
    with np.load(root/code/(file+'-cuts.npz')) as rec:
        q=rec[side+'_'+part].copy()
    if part.startswith('cap'):
        q[:,1]=np.abs(q[:,1])
    use=(q[:,0]>=lo-1.e-5)&(q[:,0]<=hi+1.e-5)
    return q[use,:2].T


def stats(x,y,span):
    # グラフの縦横表示比には依存せず、実測 mm の相隣る弦から角度を求める。
    step=int(round(span/np.median(np.diff(x))))
    slope=np.arctan2(y[step:]-y[:-step],x[step:]-x[:-step])
    turn=np.degrees(np.abs(slope[step:]-slope[:-step]))
    k=np.argmax(turn)
    return dict(samples=len(x),turn_span_mm=round(float(x[step]-x[0]),6),
                max_turn_deg=round(float(turn[k]),6),where_mm=round(float(x[k+step]),6))


def measure(root,dest):
    rows=[]
    for side in ('R','L'):
        for subset,variants in ((FIRST,HEAD),(SECOND,BODY)):
            for file,part,lo,hi,span,_,_,_ in subset:
                for key in variants:
                    x,y=data(root,key,file,part,side,lo,hi)
                    if key=='R07':
                        old=y
                    i=np.argmax(abs(y-old))
                    rows.append(dict(side=side,series=part,trial=key,low_mm=lo,high_mm=hi,
                                     **stats(x,y,span),peak_shift_mm=round(float(y[i]-old[i]),6),
                                     peak_position_mm=round(float(x[i]),6)))
    with (dest/'angles.csv').open('w',encoding='utf-8',newline='') as fp:
        writer=csv.DictWriter(fp,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def plot(root,dest,head):
    import matplotlib as mpl
    mpl.use('Agg')
    import matplotlib.pyplot as plt
    mpl.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':10,'axes.unicode_minus':False,
                         'axes.facecolor':'#fbfcfa','axes.edgecolor':'#d6dedc','axes.linewidth':.75,
                         'axes.labelcolor':'#334d56','ytick.color':'#304955','xtick.color':'#304955'})
    fig,axes=plt.subplots(4,2,figsize=(12,13.4))
    fig.subplots_adjust(left=.087,right=.976,top=.893,bottom=.074,hspace=.72,wspace=.275)
    variants=HEAD if head else BODY
    for ax,(file,part,lo,hi,span,title,hor,vert) in zip(axes.flat,FIRST if head else SECOND):
        for key in variants:
            x,y=data(root,key,file,part,'R',lo,hi)
            ax.plot(x,y,color=COLORS[key],label=key,alpha=.92,linewidth=2.1 if key in ('HD','PC','R07') else 1.35,
                    linestyle='--' if key=='R07' else '-')
        ax.set_xlim(lo,hi)
        ax.set_xlabel(hor+'  (mm)',fontsize=9)
        ax.set_ylabel(vert+'  (mm)',fontsize=9,labelpad=3)
        ax.set_title(title,loc='left',fontweight='bold',fontsize=11.5,color='#193943')
        ax.grid(True,alpha=.7,lw=.5,color='#d2dbde')
        ax.tick_params(labelsize=8.8)
    name='顔の支持面を横切る実断面' if head else '肩・腕・胸と下肢の実測線'
    fig.text(.047,.959,'M01   /   '+name,fontsize=19.6,color='#173b42',weight='bold')
    fig.text(.048,.93,'第7稿と独立した各試案。本人の右を表示。左右両方の実測値は台帳に収録。',fontsize=10.3,color='#365863')
    handles,labels=axes[0,0].get_legend_handles_labels()
    fig.legend(handles,labels,ncol=len(variants),loc='upper right',bbox_to_anchor=(.98,.983),frameon=False,
               fontsize=10.5,columnspacing=1.2,handlelength=2.)
    foot=('顎下のみ Y と Z を45°回転。U = Y + Z − 1644、D = Y − Z + 1466。' if head else
          '上腕と脚は高さごとの設計中心線に追従。内外は半幅の42%。上段右だけが腕を開いた姿勢。')
    fig.text(.047,.027,foot+' 差の読取り用に縦横の倍率は別。',fontsize=9.7,color='#45616a')
    fig.savefig(dest/('face-sections.png' if head else 'body-sections.png'),dpi=135,metadata={'Software':'M01 DV01'})
    plt.close(fig)


if __name__=='__main__':
    src,dst=map(Path,sys.argv[1:3])
    dst.mkdir(exist_ok=True,parents=True)
    measure(src,dst)
    plot(src,dst,True)
    plot(src,dst,False)
