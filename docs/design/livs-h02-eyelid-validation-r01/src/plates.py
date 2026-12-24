"""Measurement figures. Use lossless crops and labeled, unretouched render samples."""
from pathlib import Path
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont
import json,numpy as np,csv,sys,math
from eye import ROOT,STUDY,SUBJECTS
IVORY='#f5f1eb'
INK='#14292b'
MUTED='#445958'
LINE='#c8cfca'
GOLD='#e1ae64'
TEAL='#067366'
BRICK='#a04831'
LIGHT='#cce5da'
PURE='#ffffff'

@lru_cache(None)
def font(sz,style='r'):
    if style=='m':
        return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',sz)
    family='Bold' if style=='b' else 'Regular'
    return ImageFont.truetype(f'/usr/share/fonts/opentype/noto/NotoSansCJK-{family}.ttc',sz,index=0)

def label(d,x,y,text,size=24,color=INK,style='r',anchor='lt'):
    d.text((x,y),text,fill=color,font=font(size,style),anchor=anchor)

def fitted(d,x,y,text,limit,sz=24,col=INK,kind='r'):
    while d.textlength(text,font=font(sz,kind))>limit:
        sz-=1
        if sz<11:
            raise ValueError(text)
    label(d,x,y,text,sz,col,kind)

def page(w,h,tag,title,sub):
    im=Image.new('RGB',(w,h),IVORY)
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,w,152),fill=INK)
    label(d,42,20,'LIVS    /    HUMAN LIV    +    H02',19,GOLD,'m')
    label(d,w-42,20,tag+'    /    R01',19,GOLD,'m','rt')
    label(d,40,51,title,42,IVORY,'b')
    fitted(d,42,113,sub,w-84,21,LIGHT)
    return im,d

def footer(im,d,note):
    y=im.height-65
    d.line((40,y,im.width-40,y),fill=LINE,width=2)
    fitted(d,42,y+18,note,im.width-84,21,MUTED)

def at(im,source,x,y,w,h,nearest=False):
    if isinstance(source,(str,Path)):
        with Image.open(source) as f:
            return at(im,f,x,y,w,h,nearest)
    s=source.convert('RGB')
    fac=min(w/s.width,h/s.height)
    size=tuple(map(round,(s.width*fac,s.height*fac)))
    dx,dy=round(x+(w-size[0])/2),round(y+(h-size[1])/2)
    im.paste(s.resize(size,Image.Resampling.NEAREST if nearest else Image.Resampling.LANCZOS),(dx,dy))
    return dx,dy,size

def table(path):
    with open(path,encoding='utf8') as f:
        return list(csv.DictReader(f))

def onset(out,views,data):
    spec=json.loads((ROOT/'inputs/registration.json').read_text())
    concept=Image.open(ROOT/spec['path'])
    rows=table(data/'registration.csv')
    revised=any(data.glob('*-groom-only.json'))
    for marks in (False,True):
        im,d=page(1696,1136,'01   /   B' if not marks else '02   /   B',
                  '成人の目元　原画Bと正面像' if not marks else '原画座標に戻した対応点',
                  '同じ見かけ倍率。左は採用原画下段の整数画素切り出し。右は別々の新規3Dを正投影。' if not marks else
                  '丸が読取半径、十字が3D投影。赤は半径外。虹彩径は点表示に含めず、台帳で別に照合。')
        for j,p in enumerate(SUBJECTS):
            origin=spec[p]['origin']
            a,b=round(origin[0]-80),round(origin[1]-38)
            pic=concept.crop((a,b,a+160,b+76))
            file=views/(p+'-base-front-001.png')
            y=180+j*442
            local=[r for r in rows if r['subject']==p and r['kind']=='compare']
            score=sum(int(r['inside']) for r in local)
            label(d,43,y,f'{p}    /    B     160 × 76 px',24,MUTED,'m')
            label(d,854,y,p+'    /    Cycles CPU     1280 × 608 px',24,MUTED,'m')
            label(d,1652,y,f'{score} / {len(local)}',22,TEAL if score==len(local) else BRICK,'m','rt')
            at(im,pic,40,y+41,800,380,True)
            at(im,file,854,y+41,800,380)
            if marks:
                for row in [r for r in rows if r['subject']==p and r['landmark']!='irisDiameter']:
                    ux,uy=float(row['ref_x_or_d']),float(row['ref_y'])
                    px,py=float(row['back_x_or_d']),float(row['back_y'])
                    for dx,xc,yc in [(40,a,b),(854,origin[0]-80,origin[1]-38)]:
                        X,Y=dx+(ux-xc)*5,y+41+(uy-yc)*5
                        A,B=dx+(px-xc)*5,y+41+(py-yc)*5
                        r=float(row['read_radius_px'])*5
                        color='#33ecdf' if int(row['inside']) else '#ff415d'
                        for n,c in [(4,'#26221b'),(2,color)]:
                            d.ellipse((X-r,Y-r,X+r,Y+r),outline=c,width=n)
                            d.line((A-4,B,A+4,B),fill=c,width=n)
                            d.line((A,B-4,A,B+4),fill=c,width=n)
        if (data/'fixed.csv').is_file():
            note='開眼時の目頭と材質を調整した静止原本。対応点は後縁や眉の芯で、影と表面の色は別に比較。奥行き、人物の同一性、実寸は未確定。'
        elif (data/'corners.csv').is_file():
            note='目頭に面を加えた静止試作。対応点は同じ後縁の座標で、追加面の端は採点に含めない。奥行き、本人同一性、実寸は未確定。'
        elif revised:
            test=next(r for r in rows if r['subject']=='F01' and r['side']=='L' and r['landmark']=='browPeak')
            note=f"眉と睫毛の仕上げ版。女性本人の左眉山の投影誤差は {float(test['delta_px']):.3f} px。瞳孔は登録用。実寸・奥行き・同一人物性は未確定。"
        else:
            note='瞳孔は登録用。比較は各16項目。女性本人の左眉山は3.010 pxで読取半径3 pxを超過。奥行き、同一人物性、実寸は未確定。'
        footer(im,d,note)
        im.save(out/('landmarks.png' if marks else 'reference.png'))

def grid(out,name,tag,title,sub,note,items,cols=2,w=712,h=338):
    rows=math.ceil(len(items)/cols)
    im,d=page(80+cols*w+(cols-1)*20,192+rows*(h+72)+75,tag,title,sub)
    for i,(caption,src) in enumerate(items):
        x=40+(i%cols)*(w+20)
        y=186+(i//cols)*(h+72)
        fitted(d,x+1,y,caption,w,23,INK,'b')
        d.rectangle((x,y+36,x+w-1,y+35+h),fill='#eae6df')
        at(im,src,x,y+36,w,h)
    footer(im,d,note)
    im.save(out/name)

def viewsheets(out,views,data,subjects=SUBJECTS):
    measure=table(data/'eyes.csv')
    for p in subjects:
        def image(tag='front',rec='base'):
            return views/(p+'-'+rec+'-'+tag+'.png')
        pairs=[('正面','front'),('左斜め 37°　仰角 6°','oblique'),('右斜め 37°　仰角 6°','reverse'),('切り出し裏面','back'),
               ('本人の右側','other'),('本人の左側','profile'),('上方 32°','up'),('下方 32°','down'),
               ('中立灰色　面の確認','clay-front'),('光源を左へ移動','rake')]
        grid(out,p+'-views.png','03   /   ORBIT',p+'　同一原本を回り込む',
             '額から頬までの開いた局所面。同じ中立入力と光で比較し、最下段だけ材質、光の順に変更。',
             '側・斜め・上下と裏側は原画で読めない奥行きの候補。切断境界と内部は頭部全体の完成形を表していない。',
             [(s,image(k)) for s,k in pairs],w=704,h=348)
        folds=[]
        for key,name in [('base','中立'),('mono','全面被覆'),('partial','部分被覆'),('narrow','狭幅'),('wide','広幅'),('fan','外へ開く曲線')]:
            r=next(a for a in measure if (a['subject'],a['case'],a['side'])==(p,key,'L'))
            vals='  /  '.join(f'{float(x):.2f}' if x else '—' for x in [r[k+'_proj'] for k in ('inner','center','outer')])
            folds.append((name+'      '+vals,image('detail',key)))
        grid(out,p+'-folds.png','04   /   FOLD',p+'　上瞼の被覆と折れ幅',
             '本人の左眼を固定撮影。画像の左が目頭。数値は内・中・外の正面投影幅（設計mm）。横線は折れが皮膚の裏に隠れた点。',
             '可視性の判定は折れの付着点に対する皮膚の遮蔽。別のくぼみ、影、毛、外観の自然さは画像でも点検する。',
             folds,w=800,h=382)
        grid(out,p+'-edits.png','05   /   SHAPE',p+'　左右・複合入力の差',
             '同じ個体と倍率。片側編集は本人の左眼（画面右）のみ。複合は開口、眼角、厚み、被覆支持、幅を同時に変更。',
             'H01・H03・H04との局所境界を含む。口、体格、衣服、体動、表示UIはこの試験の対象外。',
             [(title,image(cam,key)) for key,title,cam in [
              ('base','元の左右差','front'),('one','本人左側のみ','front'),
              ('base','中立　正面','front'),('mix','複合　正面','front'),
              ('base','中立　斜め','oblique'),('mix','複合　斜め','oblique'),
              ('base','中立　下からの拡大','slope'),('mix','複合　下からの拡大','slope')]])
        grid(out,p+'-anatomy.png','06   /   LAYERS',p+'　眼瞼と眼窩の構成',
             '左眼の中立原本。外面と眼球を順に非表示にし、最下段だけ被覆版と比較。内部同士の交差は仕上げ版へ引き継いで修正。',
             '青緑は瞼板、黄は支持脂肪、赤は挙筋側の支持、紫は眼角の付着、砂色は眼窩。色は構造識別用。',
             [('開眼',image('detail')),('閉眼',image('closed-detail')),('眼球と支え',image('layers')),('支持形状',image('layers-only')),
              ('側面　中立',image('profile')),('側面　全面被覆',image('profile','mono'))],w=738,h=436)
        history=[(s,ROOT/'stages'/key/(p+'-base-'+cam+'.png')) for cam in ['front','oblique']
                 for key,s in [('primary','一次面'),('refined','瞼と頬の接続を調整')]]
        history+=[(s,ROOT/'stages'/key/(p+'-base-front.png')) for key,s in [
            ('desaturated','着色試作　白目と虹彩が強い'),('pigment','開口・眼球位置・色の修正'),('orbit','眉下と鼻根を調整')]]
        history+=[('現行　局所曲面を合成',image())]
        grid(out,p+'-iterations.png','07   /   STUDY',p+'　同条件で残した工程',
             '上2段は形状、下2段は材質あり。各段でポーズ・カメラ・ライトを固定。複数変更を含む制作履歴。',
             '初期原本と変更前静止画像を保存。独立な効能比較・採用審査は行っていない。',history)

if __name__=='__main__':
    mode,views,data,out=sys.argv[1:]
    out=Path(out)
    out.mkdir(exist_ok=True,parents=True)
    if mode=='intro': onset(out,Path(views),Path(data))
    if mode=='views': viewsheets(out,Path(views),Path(data))
