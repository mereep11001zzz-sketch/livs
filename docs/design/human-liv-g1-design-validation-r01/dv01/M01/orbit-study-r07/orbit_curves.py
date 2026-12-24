"""試作に使った実形状の縦断と前後方向の厚みを表示する。"""
from pathlib import Path
import numpy as np
import sys
from orbit_sections import read


def main(root,*codes):
    root=Path(root)
    colors={'R06':'#546673','A':'#b2580b','B':'#03699b','C':'#8f45a4','D':'#007649'}
    data={code:read(root/code) for code in codes}
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1220" height="836" viewBox="0 0 1220 836">',
         '<rect width="1220" height="836" fill="#fff"/>',
         '<g font-family="Noto Sans CJK JP, sans-serif" fill="#1b303b">']
    def text(x,y,word,size=15,extra=''):
        svg.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" {extra}>{word}</text>')
    def path(points,color,width=1.):
        pts=' '.join('%.3f,%.3f'%(a,b) for a,b in points)
        svg.append(f'<polyline points="{pts}" stroke="{color}" stroke-width="{width}" stroke-linejoin="round" fill="none"/>')
    text(38,44,'M01　下まぶたから頬骨へ続く面',26,'font-weight="bold"')
    text(38,76,'本人右。瞳の高さから下へ測った距離が d、前方の座標が Y。単位は mm。眼裂の縁と眼球は固定。',15)
    for i,k in enumerate(codes):
        x=674+i*101
        path([(x,36),(x+37,36)],colors[k],3)
        text(x+43,42,k,16)
    for i,spec in enumerate([
        ('瞳の直下　X = 36 mm','d','Y',8,28,4,132,147,3),
        ('同断面の傾き　隣り合う 0.5 mm の差','d','ΔY/Δd',8,24,2,-1.,1.75,.5),
        ('目尻側　X = 48 mm','d','Y',8,28,4,127,142,3),
        ('d = 11 mm　体表から眼窩内面まで','X','厚み',20,52,4,3.,11.,1.),
    ]):
        title,xunit,yunit,lo,hi,tick,low,high,tick_y=spec
        x0=85+586*(i%2)
        y0=143+332*(i//2)
        w=480
        h=231
        fx=lambda a:x0+(a-lo)/(hi-lo)*w
        fy=lambda y:y0+h-(y-low)/(high-low)*h
        text(x0-30,y0-30,title,18,'font-weight="bold"')
        text(x0-10,y0-7,yunit,12,'text-anchor="end"')
        for n in np.arange(lo,hi+.001,tick):
            t=fx(n)
            path([(t,y0),(t,y0+h)],'#e1e8eb')
            text(t,y0+h+22,'%g'%n,13,'text-anchor="middle"')
        text(x0+w+17,y0+h+22,xunit,14)
        for n in np.arange(low,high+.001,tick_y):
            t=fy(n)
            path([(x0,t),(x0+w,t)],'#84949d' if abs(n)<1e-8 else '#d6e0e5')
            text(x0-12,t+5,'%g'%n,13,'text-anchor="end"')
        for code,profile in data.items():
            x,d,p=profile['x'],profile['d'],profile['R']
            u=d
            if i==3:
                u=x
                v=(p[d==11.,:,1]-p[d==11.,:,5]).ravel()
            else:
                pos=48. if i==2 else 36.
                v=p[:,x==pos,1].ravel()
                if i==1:
                    use=(d>=8.)&(np.mod(d,.5)==0.)
                    u=d[use][:-1]+.25
                    v=np.diff(v[use])/.5
            mask=(u>=lo)&(u<=hi)
            v=v[mask]
            if not (np.isfinite(v).all() and min(v)>=low and max(v)<=high):
                raise ValueError((i,code,float(min(v)),float(max(v))))
            path(list(zip(fx(u[mask]),fy(v))),colors[code],2.2)
    text(38,775,'前方から体表に入る交点を測定。厚みはその交点から眼球の手前で体表を抜ける交点までの前後差。',15)
    text(38,801,'各図の軸倍率は異なる。形状比較の指標であり、実際の軟部組織や未観測の奥行きを測った値ではない。',15)
    (root/'profiles.svg').write_text('\n'.join(svg+['</g></svg>'])+'\n')


if __name__=='__main__':
    main(*sys.argv[1:])
