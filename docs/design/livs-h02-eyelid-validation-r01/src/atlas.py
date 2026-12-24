"""Scan the actual axis captures against separately built rig digests. Assemble full-size plates."""
from plates import *
import hashlib,shutil

def write(path,rows):
    with open(path,'w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def rgb(file):
    with Image.open(file) as im:
        return np.array(im.convert('RGB'),dtype='uint8')

def sha(x):
    return hashlib.sha256(x.tobytes()).hexdigest()

def diff(p,q):
    v=abs(p.astype(np.int16)-q)
    return dict(mae_rgb=round(float(v.mean()),6),max_rgb=int(v.max()),
                p99_rgb=round(float(np.percentile(v,99)),4),pixels_changed=int(np.any(v,axis=-1).sum()))

def collect(axes,measures,media,out,patch=None,prior=None):
    out.mkdir(exist_ok=True,parents=True)
    raw=media/'axes'
    raw.mkdir(exist_ok=True,parents=True)
    complete=[]
    history=[]
    obs={(r['subject'],r['case']):r for r in table(measures/'targets.csv') if r['side']=='L'}
    for p in SUBJECTS:
        rows={r['image']:r for r in table(axes/(p+'-renders.csv'))}
        assert len(rows)==96
        replacement={} if patch is None else {r['image']:r for r in table(patch/(p+'-renders.csv'))}
        if patch is not None:
            assert len(replacement)==4
        for fn,old in rows.items():
            row=replacement.get(fn,old)
            rec=row['case']
            path=(patch if fn in replacement else axes)/fn
            a=rgb(path)
            target=obs[p,rec]
            assert target['mesh']==row['mesh'] and target['rig']==row['geometry_and_nodes'],(p,rec,'rig mismatch')
            view=row['view']
            center=rgb(axes/(p+'-base-'+view+'.png'))
            d=diff(a,center)
            shutil.copyfile(path,raw/fn)
            complete.append(dict(**row,width=a.shape[1],height=a.shape[0],rgb_sha256=sha(a),**d))
            if prior is not None:
                first=rgb(prior/fn)
                mid=rgb(axes/fn)
                h=diff(first,mid)
                k=diff(mid,a)
                history.append(dict(image=fn,initial=sha(first),revised=sha(mid),final=sha(a),
                    cutaway=int(view=='layer'),repaint=int(fn in replacement),support_changed_pixels=h['pixels_changed'],
                    support_max=h['max_rgb'],boundary_changed_pixels=k['pixels_changed'],boundary_max=k['max_rgb']))
    write(out/'renders.csv',complete)
    print('FRAMES',len(complete),'unique',len(set(r['rgb_sha256'] for r in complete)))
    if history:
        write(out/'revision-pixels.csv',history)
        print('LAYER EDIT',sum(r['support_changed_pixels']!=0 for r in history),
              'non-cutaway',sum(r['support_changed_pixels']!=0 and not r['cutaway'] for r in history),
              'BOUNDARY EDIT',sum(r['boundary_changed_pixels']!=0 for r in history))
    cards(raw,measures,media)

def cards(raw,measures,media):
    sheet=media/'atlas'
    sheet.mkdir(exist_ok=True,parents=True)
    guide={r['axis']:r for r in table(ROOT/'inputs/targets.csv')}
    selected={(r['subject'],r['axis']):r for r in table(measures/'sensitivity.csv') if r['side']=='L'}
    panels=[('01','眼窩・眼球・開口',range(1,9),'detail'),('02','眼角・瞼縁・被覆と幅',range(9,17),'detail'),
            ('03','厚みと内部支持',range(17,25),'detail'),('04','光学・毛・動作と色',range(25,33),'detail'),
            ('05','側面で見る奥行きと厚み',[4,5,18,19],'profile'),
            ('06','下からの斜め拡大',[8,20,21,27,30],'slope'),
            ('07','眼球と皮膚を外した内部支持',[1,22,23,24],'layer')]
    for p in SUBJECTS:
        for label0,title,nums,angle in panels:
            dh=[352 if k in (28,29) else 216 for k in nums]
            im,d=page(1480,298+sum(h+83 for h in dh),p+'   /   AXES '+label0,p+'　'+title,
                      '本人左眼。三枚は低側入力・元の中立・高側入力。上の小さな数値はメッシュや材質から読み出した結果。試験値は設計単位。')
            y=185
            for j,side in enumerate(('低側','基準','高側')):
                label(d,560+364*j,y,side,23,INK,'b','mt')
            y+=54
            for i,h in zip(nums,dh):
                a=f'E{i:02d}'
                g=guide[a]
                view='brow' if i in (28,29) else angle
                r=selected[p,a]
                d.line((39,y-8,1440,y-8),fill=LINE,width=1)
                label(d,41,y+15,a,23,TEAL,'m')
                fitted(d,40,y+58,g['label'],320,28,INK,'b')
                fitted(d,40,y+106,g['observable']+'  /  '+g['unit'],320,20,MUTED)
                lo,hi=STUDY['controls'][a][1:]
                fitted(d,40,y+147,f'入力下限 {lo:g}　上限 {hi:g}',320,19,MUTED)
                if i in (1,22,23,24) and angle=='detail':
                    label(d,41,y+191,'内部は別図 07',18,BRICK)
                if i in (26,27,31):
                    label(d,41,y+191,('光への応答は未測定' if i==26 else 'コートのみ' if i==27 else '開眼と閉眼'),18,BRICK)
                for j,(tag,condition) in enumerate(((a+'-lo','low'),('base','neutral'),(a+'-hi','high'))):
                    x=384+364*j
                    val=float(r[condition])
                    label(d,x+176,y+13,f'{val:.3f}',20,INK,'m','mt')
                    with Image.open(raw/f'{p}-{tag}-{view}.png') as pic:
                        assert pic.size==(352,h)
                        im.paste(pic.convert('RGB'),(x,y+49))
                y+=h+83
            footer(im,d,'同じ視点・照明のCycles実画像を等倍掲載。見た目だけで内部や機能の成否を決めない。左右の値・量の定義は台帳を参照。')
            im.save(sheet/f'{p}-{label0}.png')

if __name__=='__main__':
    collect(*map(Path,sys.argv[1:]))
