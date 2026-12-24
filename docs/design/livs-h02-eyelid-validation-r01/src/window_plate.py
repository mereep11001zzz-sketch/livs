"""Show sensitivity to the lower limit and the spatial distribution behind the medians."""
from blink_movie import *

def load(out):
    line=table(out/'window.csv')
    rays=table(out/'station.csv')
    assert len(line)==720 and len(rays)==14640
    ref={(r['subject'],r['trial'],int(r['frame']),r['side']):r for r in table(out/'interval.csv')}
    window={}
    profile={}
    for r in line:
        k=r['subject'],r['trial'],float(r['frame']),r['side']
        floor=float(r['first_center_mm'])
        window[(*k,floor)]=r
        if k[2].is_integer():
            assert ref[k]['mesh']==r['mesh']
            if floor==.8:
                assert r['median']==ref[k]['median']
    for a in rays:
        k=a['subject'],a['trial'],float(a['frame']),a['side']
        profile.setdefault(k,[]).append(a)
    assert len(profile)==240 and len(window)==720
    for k,group in profile.items():
        assert [int(a['t_pct']) for a in group]==list(range(20,81))
        for h,col in ((.7,'near'),(.8,'depth'),(.9,'far')):
            r=window[k+(h,)]
            x=np.array([float(a[col]) for a in group])
            assert np.median(x)==float(r['median']) and x.max()==float(r['max_mm'])
            assert np.sum(x>.30)==int(r['over_030'])
    print('WINDOW sensitivity: 240 profiles x 61 sections, 3 bounds, 128 integer poses matched')
    return window,profile

def plot(out):
    win,profile=load(out)
    im,d=page(1510,1258,'17   /   BOUNDS','瞼縁のすぐ上で、手前の面が変わる',
      '早期解放の本人左眼。左は実画像と目頭からの位置別の計測。右は上縁に最も近い測定点を0.1ずつ変えた場合の中央値。')
    colors=(BRICK,TEAL,INK)
    for j,(p,t) in enumerate(zip(SUBJECTS,(22,23))):
        top=188+508*j
        k=p,'glide',t,'L'
        label(d,41,top,p+f'    /    f{t}',23,INK,'m')
        label(d,334,top,'61断面の分布',22,INK,'b')
        label(d,802,top,'開眼までの2フレームを1/8刻みで計測',22,INK,'b')
        eye=Image.open(out/raw('glide',p,t)).crop((370,64,610,224))
        im.paste(eye,(40,top+55))
        label(d,42,top+244,'測定の下端と中央値',20,MUTED,'b')
        for idx,h in enumerate((.7,.8,.9)):
            row=win[k+(h,)]
            label(d,42,top+292+43*idx,f"{h:.2f}  /  {float(row['median']):+.4f}",21,colors[idx],'m')
        bottom=top+370
        def y(v):
            return bottom-round(v*465)
        for x0,x1 in ((384,706),(858,1444)):
            for a in (0,.3,.6):
                d.line((x0,y(a),x1,y(a)),fill=LINE,width=2)
                label(d,x0-12,y(a),f'{a:.1f}',17,MUTED,'m','rm')
            if x0<500:
                for i,r in enumerate(profile[k]):
                    x=x0+round((x1-x0)*i/60)
                    val=float(r['depth'])
                    d.line((x,bottom,x,y(val)),fill=TEAL,width=4)
                    if i%20==0:
                        label(d,x,bottom+17,str(i+20)+'%',17,MUTED,'m','mt')
                count=win[k+(.8,)]['over_030']
                label(d,334,top+445,f'0.30を超えた断面　{count} / 61',20,TEAL,'b')
            else:
                def pt(i,v):
                    return x0+round((x1-x0)*i/16),y(float(v))
                for i in (0,4,8,12,16):
                    x,h=pt(i,0)
                    d.line((x,h,x,y(.64)),fill=LINE,width=2)
                    label(d,x,h+17,f'{t-1+i/8:g}',17,MUTED,'m','mt')
                for f,c in zip((.7,.8,.9),colors):
                    dots=[pt(i,win[p,'glide',t-1+i/8,'L',f]['median']) for i in range(17)]
                    d.line(dots,fill=c,width=3)
                    for x,h in dots:
                        d.ellipse((x-5,h-5,x+5,h+5),fill=c,outline=IVORY)
                step=win[p,'glide',t+.125,'L',.8]['upper_step_mm']
                label(d,802,top+445,f"f{t} → f{t+.125}　上瞼の頂点移動は最大 {float(step):.4f} mm",20,INK,'b')
    footer(im,d,'棒は従来の下端0.80。折れ線は茶0.70・緑0.80・濃紺0.90。谷も移動も設計mm。閾値0.30は分布を見る補助線。')
    im.save(out/'bounds.png')

if __name__=='__main__':
    plot(Path(sys.argv[1]))
