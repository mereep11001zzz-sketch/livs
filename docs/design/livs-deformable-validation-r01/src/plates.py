"""Layout of sampled Blender/C++ inspection images, and measurements drawn in world units."""
from functools import lru_cache
from pathlib import Path as P
import csv, json, math, sys, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from audit import triangles,guides
from independent import topology

HOME=P(__file__).resolve().parents[1]
W=1600
INK='#172C37'; SUB='#435D65'; PAPER='#F4F3EC'; WHITE='#FFFFFF'; GRID='#D4DEDC'
TEAL='#00736E'; RED='#BC4324'; GOLD='#AD7214'; VIOLET='#61559C'; BLUE='#24578C'
T=np.arange(61)/30
COLORS=[TEAL,RED,BLUE,VIOLET]
FONT=P('/usr/share/fonts/opentype/noto')
NUM=P('/usr/share/fonts/truetype/dejavu')
@lru_cache(None)
def font(size,bold=False,mono=False):
    if mono: path=NUM/('DejaVuSansMono-Bold.ttf' if bold else 'DejaVuSansMono.ttf')
    else: path=FONT/('NotoSansCJK-Bold.ttc' if bold else 'NotoSansCJK-Regular.ttc')
    return ImageFont.truetype(str(path),size,index=0)
def txt(d,x,y,s,size=24,col=INK,bold=False,align='lm',mono=False,limit=None):
    f=font(size,bold,mono)
    if limit and d.textlength(s,font=f)>limit:
        size=int(size*limit/d.textlength(s,font=f))
        f=font(size,bold,mono)
    d.text((x,y),s,font=f,fill=col,anchor=align)
def rule(d,x0,y0,x1,y1,col=GRID,width=2):
    d.line((x0,y0,x1,y1),fill=col,width=width)
def data(path,**filters):
    with (HOME/path).open() as src:
        return [r for r in csv.DictReader(src) if all(r[k]==str(v) for k,v in filters.items())]
def vals(rows,key):return np.asarray([float(r[key]) for r in rows])
def B(c,k):return vals(data('evidence/blender.csv',case=c),k)
def box(n,label,title,sub,h):
    im=Image.new('RGB',(W,h),PAPER)
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,20,h),fill=TEAL)
    txt(d,80,52,'LIVS  /  R01     '+label,23,TEAL,True,mono=True)
    txt(d,W-66,52,n,24,SUB,True,'rm',True)
    rule(d,80,86,W-66,86)
    txt(d,76,139,title,48,INK,True,limit=1445)
    txt(d,80,203,sub,25,SUB,limit=1445)
    return im,d
def finish(im,d,out,name,s,ref):
    y=im.height-98
    rule(d,80,y,W-66,y)
    txt(d,80,y+33,s,22,INK,True,limit=1452)
    txt(d,80,y+70,ref,18,SUB,mono=True,limit=1452)
    im.save(out/(name+'.png'),compress_level=6)
    print('PLATE',name,im.size,flush=True)
def frames(im,d,stills,y,case,indices,title,comment,col=TEAL):
    d.rectangle((80,y,89,y+32),fill=col)
    txt(d,105,y+15,title,26,INK,True,limit=610)
    txt(d,1534,y+15,comment,22,SUB,align='rm',limit=802)
    for j,i in enumerate(indices):
        x=80+368*j
        src=stills/case/(f'{i:03d}.png' if isinstance(i,int) else i+'.png')
        with Image.open(src) as shot: im.paste(shot.convert('RGB').resize((350,350),Image.Resampling.LANCZOS),(x,y+52))
        if isinstance(i,int):
            label=f'F{i:02d}   {(i-1)/30:.3f} s'
            d.rectangle((x,y+52,x+166,y+86),fill=INK)
            txt(d,x+9,y+68,label,18,WHITE,True,mono=True)
def legend(d,x,y,items,size=21):
    for title,c in items:
        rule(d,x,y,x+32,y,c,6)
        txt(d,x+43,y,title,size,INK)
        x+=64+int(d.textlength(title,font=font(size)))
def axes(d,x,y,w,h,xlim,ylim,xt,yt,title,items,xformat='g',yformat='g',ratio=False):
    d.rectangle((x,y,x+w,y+h),fill=WHITE)
    txt(d,x+22,y+32,title,24,INK,True,limit=w-40)
    legend(d,x+22,y+76,items,20)
    left,top,right,bottom=x+83,y+115,x+w-42,y+h-45
    if ratio:
        f=min((right-left)/(xlim[1]-xlim[0]),(bottom-top)/(ylim[1]-ylim[0]))
        dx=(right-left-f*(xlim[1]-xlim[0]))*.5;dy=(bottom-top-f*(ylim[1]-ylim[0]))*.5
        left+=dx;right-=dx;top+=dy;bottom-=dy
    def point(a,b):
        return (left+(a-xlim[0])/(xlim[1]-xlim[0])*(right-left),
                bottom-(b-ylim[0])/(ylim[1]-ylim[0])*(bottom-top))
    for a in xt:
        xx,_=point(a,0)
        rule(d,xx,top,xx,bottom,GRID,1)
        txt(d,xx,bottom+22,format(a,xformat),17,SUB,align='mm',mono=True)
    for b in yt:
        _,yy=point(0,b)
        rule(d,left,yy,right,yy,SUB if b==0 else GRID,2 if b==0 else 1)
        txt(d,left-11,yy,format(b,yformat),17,SUB,align='rm',mono=True)
    return point
def curve(d,pt,a,b,color,width=4,dots=0):
    q=[pt(x,y) for x,y in zip(a,b)]
    d.line(q,fill=color,width=width,joint='curve')
    if dots:
        for x,y in q[::dots]:
            d.ellipse((x-5,y-5,x+5,y+5),fill=color)
def section(d,pt,xyz,faces,axis,c,width=5):
    # Exact noncoplanar triangle/plane segments. Horizontal coordinate X or Y, vertical Z.
    for tri in xyz[faces]:
        if tri[:,axis].min()>0 or tri[:,axis].max()<0:continue
        line=[]
        for u,v in zip(tri,np.roll(tri,-1,axis=0)):
            if u[axis]==0:line.append(u)
            if u[axis]*v[axis]<0:line.append(u+(v-u)*(-u[axis]/(v[axis]-u[axis])))
        if len(line)==2:
            p=[pt(r[1-axis],r[2]) for r in line]
            d.line(p,fill=c,width=width)
            for x,y in p:
                d.ellipse((x-width/2,y-width/2,x+width/2,y+width/2),fill=c)
def rest(source,c):
    js=json.loads((source/'contract'/(c+'.json')).read_text())
    points=np.fromfile(source/'raw'/(c+'.f32'),'<f4').reshape(61,-1,3).astype(float)*1000
    return points,triangles(np.array(js['faces'])),js
def drape(src,stills,out):
    im,d=box('01   /   CP01','CLOTH     /     BLENDER 4.3.2','曲げを変えると、垂れ方と折れ数はどう変わるか',
        '同じ直径 300 mm の円形布と直径 180 mm の台。中央 25 点を固定し、曲げ剛性の設定値だけを変えた。',1600)
    settings=[('disk_soft',TEAL,'A   /   曲げ  3.2'),('disk_firm',RED,'B   /   曲げ  25.0')]
    for j,(c,col,title) in enumerate(settings):
        q=data('evidence/blender.csv',case=c)[-1]
        note=f"2 秒後　Kd {float(q['drape_Kd']):.3f}　折れ {q['lobes']} 山　縁の平均落差 {float(q['mean_drop_mm']):.1f} mm"
        frames(im,d,stills,250+422*j,c,[1,10,31,61],title,note,col)
    pt=axes(d,80,1100,710,367,(0,2),(.2,1.05),[0,.5,1,1.5,2],[.2,.4,.6,.8,1],
        'ドレープ係数 Kd  /  横軸は時間（秒）',[('A',TEAL),('B',RED)])
    cut=axes(d,816,1100,718,367,(-165,165),(85,200),[-150,-90,0,90,150],[90,120,150,180],
        '2 秒後の断面  /  Y = 0、X と Z（mm）',[('A',TEAL),('B',RED),('固定台',SUB)],ratio=True)
    d.rectangle((*cut(-90,180),*cut(90,85)),fill='#E0E6E6',outline=SUB,width=2)
    for c,col,_ in settings:
        curve(d,pt,T,B(c,'drape_Kd'),col)
        v,f,_=rest(src,c)
        section(d,cut,v[-1],f,1,col)
    finish(im,d,out,'01-drape','上面投影の面積から台の分を引いて正規化。両方とも終端まで運動があり、静的な実物の生地値は未確定。',
           'assets/disk_{soft,firm}.blend    /    evidence/blender.csv    /    evidence/derived/drape_sampling.csv')
def pinned(src,stills,out):
    im,d=box('02   /   CP02','CLOTH     /     BLENDER 4.3.2','ピンで支えた布が球を回り込む',
        '320 × 280 mm、17 × 15 点。上辺の 17 点を保持して自由端を落とした。球の半径は 95 mm。',1300)
    frames(im,d,stills,250,'pin',[1,8,31,61],'重力と球への接触','最大伸び 6.24%　最小すき間 3.79 mm　ピン移動 0 mm')
    cut=axes(d,80,680,710,492,(-250,165),(100,410),[-200,-100,0,100],[100,200,300,400],
        '布の断面  /  X = 0、Y と Z（mm）',[('0 秒',GOLD),('0.23 秒',RED),('2 秒',TEAL)],ratio=True)
    d.ellipse((*cut(-95,325),*cut(95,135)),fill='#E1E8E7',outline=SUB,width=2)
    v,f,_=rest(src,'pin')
    for i,c in [(0,GOLD),(7,RED),(60,TEAL)]:section(d,cut,v[i],f,0,c)
    pt=axes(d,816,680,718,288,(0,2),(0,65),[0,.5,1,1.5,2],[0,20,40,60],
        '球面からの最小距離（mm） /  横軸は時間（秒）',[('布の三角形と球',TEAL),('設定厚の合計 4 mm',RED)])
    curve(d,pt,[0,2],[4,4],RED,3)
    curve(d,pt,T,B('pin','obstacle_gap_mm'),TEAL,4,5)
    txt(d,835,1012,'最小距離の計り方',24,INK,True)
    txt(d,835,1059,'各三角形で球心に最も近い点を探し、半径を引いた。',22,SUB)
    txt(d,835,1101,'面と球の交差は観測せず。4 mm に対し最大 0.21 mm',22,SUB)
    txt(d,835,1142,'の厚さ不足がある。連続時間の無貫通は未検証。',22,SUB)
    finish(im,d,out,'02-pin','自己接触を切った対照でも今回は自己交差なし。球の接触を切った C++ 対照は別途測定した。',
           'assets/pin.blend    /    assets/pin_off.blend    /    evidence/blender.csv    /    X = 0 section')
def layers(src,stills,out):
    im,d=box('03   /   CP05','CONTACT     /     BLENDER 4.3.2','二層の上下が入れ替わった瞬間',
        '二枚の布を 30 mm 離し、下の布の左右だけを固定。一つのメッシュの中で、離れた二枚を同時に解いた。',1600)
    frames(im,d,stills,250,'layers',[1,3,4,6],'自己接触あり　/　各層 6 mm','上の布は下の布の上に留まる。全 61 枚で最小 12.00 mm。')
    frames(im,d,stills,672,'layers_off',[1,3,4,6],'自己接触なし　/　失敗対照','F03 と F04 の間に橙の布が下へ抜ける。面交差数だけでは見落とす。',RED)
    pt=axes(d,80,1100,710,367,(0,167),(-82,36),[0,33,67,100,133,167],[-80,-40,0,30],
        '上下の符号付き距離（mm） /  横軸は時間（ms）',[('接触あり',TEAL),('接触なし',RED)])
    cut=axes(d,816,1100,718,367,(-150,150),(215,310),[-140,-70,0,70,140],[220,250,280,310],
        'F04 の断面  /  Y = 0、X と Z（mm）',[('下層・接触あり',TEAL),('上層・あり',GOLD),('上層・なし',RED)],ratio=True)
    for c,col in [('layers',TEAL),('layers_off',RED)]:
        curve(d,pt,T[:6]*1000,B(c,'layer_z_mm')[:6],col,4,1)
        v,f,info=rest(src,c)
        if c=='layers':section(d,cut,v[3],f[f[:,0]<info['split']],1,col)
        section(d,cut,v[3],f[f[:,0]>=info['split']],1,GOLD if c=='layers' else RED)
    finish(im,d,out,'03-layers','下層を鉛直に投影できる上層 99 点の最小値を追跡。接触なしでは +12.71 mm から −9.52 mm に変わった。',
           'assets/layers{,_off}.blend    /    evidence/blender.csv    /    layer_z_mm, covered_samples, cross_layer_pairs')

def coupons(src,stills,out):
    im,d=box('04   /   CP02','DIRECTION     /     BLENDER + C++','縦と横の差をどこまで再現できるか',
        '同寸 120 × 320 mm の垂直試験片を自重で引く。Blender では試験片ごとに、荷重方向の張力設定を変えた。',1220)
    for j,c in enumerate(['warp','weft']):
        x=80+736*j
        title=['縦糸方向  /  張力 65','横糸方向  /  張力 12'][j]
        txt(d,x,260,title,25,COLORS[j],True)
        for k,i in enumerate([1,61]):
            sx=x+365*k
            with Image.open(stills/c/f'{i:03d}.png') as shot: im.paste(shot.convert('RGB').resize((350,350),Image.Resampling.LANCZOS),(sx,300))
            txt(d,sx+20,329,f'F{i:02d}',19,INK,True,mono=True)
        txt(d,x,688,f"2 秒後の平均伸び　{B(c,'load_strain_pct')[-1]:.5f}%",25,INK,True)
    pt=axes(d,80,742,710,337,(0,2),(0,.04),[0,.5,1,1.5,2],[0,.01,.02,.03,.04],
        '荷重方向の平均伸び（%） /  横軸は時間（秒）',[('縦',TEAL),('横',RED)])
    for c,col in [('warp',TEAL),('weft',RED)]:
        curve(d,pt,T,B(c,'load_strain_pct'),col,4,10)
    d.rectangle((816,742,1534,1079),fill=WHITE)
    txt(d,840,780,'C++   /   同じ布に二方向の係数を設定',25,INK,True)
    for j,label in enumerate(['主軸の剛性設定','X（N/m）','Y（N/m）','最大伸び']):
        txt(d,[840,1050,1208,1370][j],848,label,20,SUB)
    rule(d,840,873,1510,873)
    for j,(s,a,b,c) in enumerate([('基準',165,490,'base'),('縦横を交換',490,165,'grain90')]):
        m=data('native/trials.csv',kind='cloth',trial=c)[0]
        for k,u in enumerate([s,str(a),str(b),f"{float(m['max_stretch_pct']):.2f}%"]):
            txt(d,[840,1050,1208,1370][k],910+56*j,u,23,COLORS[j],True)
    txt(d,840,1030,'球と風を含む試験。上の試験片とは荷重が異なる。',22,SUB)
    finish(im,d,out,'04-grain','試験片の差は小さく、見た目だけでは判定できない。張力と曲げはいずれも人工値で、実在生地への校正は未実施。',
           'assets/{warp,weft}.blend    /    evidence/blender.csv    /    native/input/cloth_{base,grain90}.cfg    /    native/trials.csv')

def hair(src,stills,out):
    im,d=box('05   /   HP01–03','GUIDES     /     HAIR CURVES + CLOTH','直毛とカールを同じ板に固定して揺らす',
        '支持面を右へ 60 mm、左へ 28 mm 移して戻す。風向も途中で反転。4 ガイドから 32 本を描画し、撮影時の表示半径を 2.6 倍にした。',1480)
    frames(im,d,stills,250,'hair',[1,23,38,61],'支持面と風を動かした結果','左から 101 ～ 104。画面の太さは衝突判定に使っていない。')
    keys=[('101',TEAL),('102',RED),('103',BLUE),('104',VIOLET)]
    pt=axes(d,80,684,710,377,(0,2),(-125,125),[0,.5,1,1.5,2],[-100,-50,0,50,100],
        '毛先の X 変位（mm） /  横軸は時間（秒）',keys+[('板',INK)])
    cv=axes(d,816,684,718,377,(0,2),(0,28),[0,.5,1,1.5,2],[0,7,14,21,28],
        '総曲がり角 ÷ 弧長（1/m） /  横軸は時間（秒）',keys)
    X=[88,258,480,752,1050,1310]
    for x,s in zip(X,['根の ID','形状','静止弧長（mm）','静止曲率（1/m）','弧長変化の範囲（%）','球との最小距離']):
        txt(d,x,1110,s,21,SUB,True)
    rule(d,80,1134,1534,1134)
    for i,(key,col) in enumerate(keys):
        p=data('evidence/guides.csv',case='hair',id=key)
        xv=vals(p,'tip_x_mm')
        curve(d,pt,T,xv-xv[0],col)
        k=vals(p,'mean_turn_per_m')
        curve(d,cv,T,k,col)
        strain=vals(p,'delta_pct')
        lo,hi=np.round([strain.min(),strain.max()],3)+0.
        v=[key,('カール' if i%2 else '直毛'),f"{float(p[0]['rest_mm']):.0f}",f'{k[0]:.2f}',f'{lo:.3f} ～ {hi:.3f}',f"{min(vals(p,'gap_mm')):.2f} mm"]
        for x,s in zip(X,v):txt(d,x,1166+53*i,s,23,col if x==88 else INK,x==88)
    curve(d,pt,T,B('hair','support_x_mm'),INK,3,10)
    finish(im,d,out,'05-guides','根は支持面の UV に追従。毛の動きは幅 5 mm のリボン 4 本を Cloth で解いて得た。繊維同士の接触とねじりは未実装。',
           'assets/hair.blend    /    contract/hair.json    /    evidence/guides.csv    /    evidence/blender.csv')

def hair_contact(src,stills,out):
    im,d=box('06   /   HP03–04','CONTACT     /     BLENDER 4.3.2','長い直毛の軌跡を、球の接触あり・なしで比べる',
        'ガイド 103 の全 24 線分を使用。球・支持面・風の設定は共通。下段のすき間は各時点の 4 本すべてで最も小さい値。',1510)
    frames(im,d,stills,250,'hair',[20,26,29,36],'接触あり   /   動く支持面と風','表示半径 2.6 倍　障害物の半径 42 mm')
    y=688
    for i,frame in enumerate([20,26,29,36]):
        x=80+368*i
        d.rectangle((x,y,x+350,y+329),fill=WHITE)
        txt(d,x+18,y+31,f'F{frame:02d}   /   XZ',19,SUB,True,mono=True)
        def plane(u,v):return x+175+(u-113)*1.84,y+183-(v-275)*1.84
        d.ellipse((*plane(71,317),*plane(155,233)),fill='#DFE5E6',outline=SUB,width=2)
        for k,col in [('hair_free',RED),('hair',TEAL)]:
            v=guides(rest(src,k)[0])[frame-1,2]
            near=v[(v[:,2]>204)&(v[:,2]<345)]
            curve(d,plane,near[:,0],near[:,2],col,4,1)
    legend(d,80,1050,[('接触あり',TEAL),('接触なし',RED),('球面の投影',SUB)])
    txt(d,1534,1050,'XZ 投影の拡大。奥行きを含む 3D 距離は下の計測値で判定した。',20,SUB,align='rm')
    pt=axes(d,80,1094,710,286,(0,2),(-40,40),[0,.5,1,1.5,2],[-40,-20,0,20,40],
        '球からのすき間（mm） /  横軸は時間（秒）',[('接触あり',TEAL),('接触なし',RED)])
    q=axes(d,816,1094,718,286,(0,2),(0,110),[0,.5,1,1.5,2],[0,25,50,75,100],
        '基準からの最大毛先差（mm） /  横軸は時間（秒）',[('風を切る',BLUE),('接触を切る',RED)])
    a=guides(rest(src,'hair')[0])
    for c,col in [('hair',TEAL),('hair_free',RED)]:
        curve(d,pt,T,B(c,'obstacle_gap_mm'),col)
    for c,col in [('hair_calm',BLUE),('hair_free',RED)]:
        b=guides(rest(src,c)[0])
        delta=np.linalg.norm(a[:,:,-1]-b[:,:,-1],axis=-1)
        curve(d,q,T,delta.max(1),col)
    finish(im,d,out,'06-hair-contact','球の接触ありでガイドの最小すき間は 3.85 mm。接触を切ると最大 33.90 mm 内部へ入り、同時刻の毛先に最大 104.27 mm の差が出た。',
           'assets/hair{,_free,_calm}.blend    /    evidence/guides.csv    /    evidence/hair_controls.csv')
def branch(kind,stills,out):
    hair=kind=='hair'
    number='08' if hair else '07'
    name='毛' if hair else '布'
    title=name+'の同じ保存状態から、風だけを変える'
    sub='960 Hz・16 反復。0.50 秒の位置と速度を復元して分岐し、板の動きと球の移動は共通にした。' if hair else '960 Hz・16 反復。0.50 秒で分岐し、ピンと球は共通にした。橙の線が動かしたピン列。'
    im,d=box(number+'   /   DP01, 03','SOLVER     /     C++17     /     '+kind.upper(),title,sub,1580)
    mx=1.6 if hair else 43/30
    ix=[16,28,round(30*mx)+1,61]
    note='直毛を青緑、カールを橙で表示。ガイド半径は図示用 2.6 mm。' if hair else '17 × 15 点、最大伸び 4.79%　球からの最小距離 2.00 mm'
    frames(im,d,stills,250,kind+'_base',ix,'基準   /   風あり',note)
    frames(im,d,stills,672,kind+'_no_wind',ix,'分岐   /   風なし','分岐時点で全点の差がゼロであることを確認済み。',RED)
    top=170 if hair else 220
    a=axes(d,80,1100,710,347,(.5,2),(0,top),[.5,1,1.5,2],list(range(0,top,50)),
        '同一時刻の自由点の差（mm） /  横軸は時間（秒）',[('最大',TEAL),('二乗平均平方根',RED)])
    r=data('evidence/derived/response.csv',kind=kind,trial='no_wind')
    for k,c in [('max_free_mm',TEAL),('rms_free_mm',RED)]:curve(d,a,vals(r,'t_s'),vals(r,k),c)
    b=axes(d,816,1100,718,347,(0,2),(0,2.6 if hair else 11),[0,.5,1,1.5,2],[0,.5,1,1.5,2,2.5] if hair else [0,2,4,6,8,10],
        '基準の運動エネルギー（'+('μJ' if hair else 'mJ')+'） /  横軸は時間（秒）',[('60 Hz で抽出',BLUE),('外部入力の終了',GOLD)])
    sample=data('evidence/derived/buckets60.csv',kind=kind)
    curve(d,b,[1.58,1.58],[0,2.6 if hair else 11],GOLD,3)
    curve(d,b,vals(sample,'t_end_s'),vals(sample,'end_kinetic_J')*(1e6 if hair else 1e3),BLUE)
    peak=vals(r,'max_free_mm').max()
    finish(im,d,out,number+'-cpu-'+kind,f'最大の差は {mx:.3f} 秒の {peak:.2f} mm。1.25 秒から同じ入力で再開した場合は、終端までの全 46 標本で位置・速度が一致した。',
           'native/input/'+kind+'_{drive,no_wind}.keys    /    native/branches.csv    /    native/restart.csv    /    evidence/derived/response.csv')
def clocks(out):
    im,d=box('09   /   DP01','SENSITIVITY     /     C++17','刻みを細かくすると伸びは減る。計算時間は増える',
        '同じ初期形状、同じ運動と風、反復 16 回。1/60 秒を 1・2・4・8・16 回に分けた 2 秒間の単体試験。',1500)
    series=['dt60','dt120','dt240','dt480','base']
    desc=[('布',TEAL),('毛',RED)]
    def panel(col,row,name,key,ymax,ticks,src):
        pt=axes(d,80+736*col,250+376*row,715,352,(0,4),(0,ymax),[],ticks,name,desc)
        for j,k in enumerate(['60','120','240','480','960']):
            px,py=pt(j,0)
            txt(d,px,py+22,k,17,SUB,align='mm',mono=True)
        for typ,c in [('cloth',TEAL),('hair',RED)]:
            q=[float(data(src,kind=typ,trial=t)[0][key]) for t in series]
            curve(d,pt,range(5),q,c,4,1)
    panel(0,0,'最大伸び（%） /  横軸は Hz、倍ごと','max_stretch_pct',100,[0,25,50,75,100],'native/trials.csv')
    panel(1,0,'最大 XPBD 残差（mm） /  横軸は Hz、倍ごと','residual_mm',20,[0,5,10,15,20],'native/trials.csv')
    panel(0,1,'1/60 秒分の CPU 時間 p95（ms） /  横軸は Hz','frame60_cpu_p95_ms',18,[0,4,8,12,16],'evidence/derived/independent.csv')
    panel(1,1,'最大圧縮（%） /  横軸は Hz、倍ごと','max_compression_pct',30,[0,10,20,30],'native/trials.csv')
    X=[82,334,537,750,1005,1270]
    for x,s in zip(X,['960 Hz','反復数','布の伸び','毛の伸び','布 p95（ms）','毛 p95（ms）']):
        txt(d,x,1025,s,22,SUB,True)
    rule(d,80,1054,1534,1054)
    for j,t in enumerate(['iter4','base','iter32','coarse','fine']):
        pair=lambda src,k:[float(data(src,kind=z,trial=t)[0][k]) for z in ('cloth','hair')]
        ex=pair('native/trials.csv','max_stretch_pct')
        cost=pair('evidence/derived/independent.csv','frame60_cpu_p95_ms')
        row=[['基本分割','基本分割','基本分割','粗い分割','細かい分割'][j],str([4,16,32,16,16][j]),*[f'{v:.2f}%' for v in ex],*[f'{v:.2f}' for v in cost]]
        for x,s in zip(X,row):txt(d,x,1095+56*j,s,24,INK if j!=1 else TEAL,j==1)
    finish(im,d,out,'09-sensitivity','CPU 時間はサブステップの実測を 1/60 秒ごとに合計し、120 区間から p95 を計算。描画、入出力、ゲーム処理は含まない。',
           'native/trials.csv    /    native/traces/*.csv.gz    /    evidence/derived/independent.csv    /    evidence/derived/buckets60.csv')
def fine(cpu,stills,out):
    im,d=box('10   /   DP01','FAILURE     /     C++17','細かく分けた布に自己交差が残った',
        '960 Hz・16 反復、同じ入力。布どうしの衝突応答は未実装。上段が 255 点、下段が 957 点。',1650)
    frames(im,d,stills,250,'cloth_match',[24,36,45,50],'基準　17 × 15','最大伸び 4.79%　自己交差を観測した時点 0 / 121')
    frames(im,d,stills,672,'cloth_fine',[24,36,45,50],'細分化　33 × 29','最大伸び 22.41%　自己交差を観測した時点 2 / 121',RED)
    r=data('evidence/derived/fine_overlap.csv')
    v=np.fromfile(cpu/'raw/cloth_fine/frames.f64','<f8').reshape(-1,957,6)[:,:,:3]*1000
    f=topology(33,29)
    for idx,k in enumerate((83,84)):
        rows=[a for a in r if abs(float(a['t_s'])-k/60)<1.e-6]
        segments=np.array([[[float(a[str(b)+s+'_mm']) for s in 'xyz'] for b in (0,1)] for a in rows])
        ids=sorted(set(int(a[v]) for a in rows for v in ('i','j')))
        # Fixed isometric projection onto the same axes, common scale for both details.
        def xy(p):return p @ np.array([[.89442719,.18257419],[.44721360,-.36514837],[0,.91287093]])
        center=xy(segments.mean((0,1)))
        x=80+736*idx;y=1100
        d.rectangle((x,y,x+718,y+416),fill=WHITE)
        txt(d,x+24,y+37,f'{k/60:.4f} 秒　交差した三角形 {len(rows)} 組',25,INK,True)
        def proj(points):return (xy(points)-center)*10.0+[x+357,y+233]
        for elem in ids:
            pts=proj(v[k,f[elem]])
            col=TEAL if elem<1500 else BLUE
            d.line([tuple(p) for p in pts[[0,1,2,0]]],fill=col,width=3,joint='curve')
        for q in segments:
            d.line([tuple(p) for p in proj(q)],fill=RED,width=7)
        rule(d,x+33,y+368,x+133,y+368,INK,4)
        txt(d,x+83,y+395,'10 mm',18,INK,align='mm',mono=True)
    finish(im,d,out,'10-overlap','下の拡大図は交差した面だけを投影。赤は各面の交線。Blender の独立検出と倍精度の辺・面検査で 11 組すべてが一致した。',
           'evidence/derived/cloth_intersections.csv    /    evidence/derived/fine_overlap.csv    /    native/input/cloth_fine.shape')

def views(stills,out):
    im,d=box('11   /   CP, HP','INSPECTION     /     BLENDER 4.3.2','同じ原本を六方向から見る',
        '円形布・ピン布・二層布は 2.000 秒、毛は 0.967 秒。無彩色の検査用材質を適用し、試料ごとに六方向の倍率を揃えた。',2020)
    keys=['front','right','back','left','top','bottom']
    for j,label in enumerate(['正面  −Y','右  +X','背面  +Y','左  −X','上  +Z','下  −Z']):
        txt(d,196+244*j,260,label,21,SUB,True,'mm')
    for i,(case,title,span) in enumerate([('disk_soft','円形布  A',368),('disk_firm','円形布  B',368),
            ('pin','ピン布',565),('layers','二層布',411),('hair','直毛とカール',659)]):
        y=303+319*i
        txt(d,80,y,title,23,INK,True)
        txt(d,1534,y,f'画面幅  {span} mm',20,SUB,align='rm')
        for j,key in enumerate(keys):
            with Image.open(stills/case/(key+'.png')) as shot:
                im.paste(shot.convert('RGB').resize((234,234),Image.Resampling.LANCZOS),(80+244*j,y+34))
    finish(im,d,out,'11-views','画面に向けた軸の符号はカメラを置いた側を示す。毛は表示半径 2.6 倍。上と下の視点では支持具に隠れる箇所がある。',
           'src/film.py    /    evidence/shots/gray.jsonl.gz    /    Cycles CPU    /    Orthographic')

def compare(stills,out):
    im,d=box('12   /   DP01','SAMPLING     /     C++17','同じ時刻でも、反復数と分割数で形が変わる',
        '全列で同じ画角を使用。布は 1.633 秒、毛は 1.467 秒。表示したパーセントは各条件で記録した 2 秒間の最大伸び。',2070)
    for i,(label,variant) in enumerate([('基準','match'),('刻みを粗く','dt60'),('反復を減らす','iter4'),
                                      ('粗く分割','coarse'),('細かく分割','fine'),('球接触なし','pass_through')]):
        y=282+i*274
        d.rectangle((80,y,1534,y+255),fill=WHITE)
        txt(d,105,y+44,label,26,TEAL if not i else RED if i==5 else INK,True)
        for j,kind in enumerate(['cloth','hair']):
            stamp='050' if kind=='cloth' else '045'
            if i==5: stamp='036' if kind=='cloth' else '024'
            with Image.open(stills/(kind+'_'+variant)/(stamp+'.png')) as shot:
                im.paste(shot.convert('RGB').resize((255,255),Image.Resampling.LANCZOS),(392+568*j,y))
            r=data('native/trials.csv',kind=kind,trial='base' if variant=='match' else variant)[0]
            if not j:
                txt(d,105,y+108,r['hz']+' Hz',24,SUB,mono=True)
                txt(d,105,y+150,r['iterations']+' 反復',24,SUB)
            labels=['布' if not j else '毛',f"{r['n']} 点",f"伸び {float(r['max_stretch_pct']):.2f}%",f"侵入 {float(r['intrusion_mm']):.2f} mm"]
            for k,v in enumerate(labels):txt(d,671+j*568,y+40+55*k,v,22,RED if k==3 and i==5 else INK,k==0)
    finish(im,d,out,'12-resolutions','最下段だけは侵入時の例で、布は 1.167 秒、毛は 0.767 秒。侵入量も 2 秒間の最大値。分割間の対応点の比較は台帳に収録。',
           'native/sensitivity.csv    /    native/trials.csv    /    evidence/shots/{native,match}.jsonl.gz')

def check_shots(folder,target):
    import gzip
    target.mkdir(parents=True,exist_ok=True)
    captured=set()
    seen=[]
    for file,count in [('baked',445),('gray',30),('native',294),('match',10)]:
        name=file+'.jsonl'
        stream=(folder/name).read_bytes()
        rs=[json.loads(line) for line in stream.splitlines()]
        assert len(rs)==count,(file,len(rs),count)
        for r in rs:
            key,frame,view=r['case'],r['frame'],r['view']
            p=folder/key/((view if file=='gray' else f'{frame:03d}')+'.png')
            assert p not in captured and hashlib.sha256(p.read_bytes()).hexdigest()==r['output_sha']
            captured.add(p)
            with Image.open(p) as image:
                size=384 if file=='gray' else 576
                assert image.size==(size,size)
                image.verify()
            if file=='gray' or file=='baked':
                expected=data('evidence/authoring.csv',case=key)[0]['asset_sha256']
            else:
                k,trial=key.split('_',1)
                if trial=='match' or (frame<16 and trial=='no_wind'):trial='base'
                expected=data('native/trials.csv',kind=k,trial=trial)[0]['trajectory_sha']
            assert expected==r['source_sha']
        seen.extend(rs)
        (target/(name+'.gz')).write_bytes(gzip.compress(stream,mtime=0))
        print('CHECKED',name,len(rs),'renders',round(sum(r['seconds'] for r in rs),2),'s')
    for names in [('disk_soft','disk_firm'),('layers','layers_off'),('hair','hair_free','hair_calm'),('warp','weft'),
                  ('pin','pin_off'),('cloth_base','cloth_no_wind'),('hair_base','hair_no_wind'),
                  *[tuple(k+'_'+g for g in ('match','dt60','iter4','coarse','fine','pass_through')) for k in ('cloth','hair')]]:
        assert len({(tuple(r['camera_to_world']),r['ortho_m']) for r in seen if r['case'] in names and r['view'] in ('oblique','solver')})==1,names
    assert set(folder.glob('*/*.png'))==captured
    print('Verified cameras, assets and',len(captured),'source renders')

def main():
    src,cpu,stills,out=map(lambda p:P(p).resolve(),sys.argv[1:5])
    out.mkdir(parents=True,exist_ok=True)
    check_shots(stills,out.parent/'shots')
    drape(src,stills,out)
    pinned(src,stills,out)
    layers(src,stills,out)
    coupons(src,stills,out)
    hair(src,stills,out)
    hair_contact(src,stills,out)
    for name in ('cloth','hair'):branch(name,stills,out)
    clocks(out)
    fine(cpu,stills,out)
    views(stills,out)
    compare(stills,out)

if __name__=='__main__':main()
