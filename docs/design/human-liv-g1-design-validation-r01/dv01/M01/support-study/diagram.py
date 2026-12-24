"""断面番号を合わせ、奥行きと明度の読みを並べる。画像を入力せず CSV の値だけを作図。"""
import csv
from pathlib import Path
import sys


def diagram(out):
    a=['<svg xmlns="http://www.w3.org/2000/svg" width="1480" height="570" viewBox="0 0 1480 570">',
       '<title>眉間・内眼窩で面と陰が移る高さ</title>',
       '<desc>本人右のX12、正中、左のX−12で、Z1686～1706 mmの前面Yと目元の明度を第9稿と試案で比較。</desc>',
       '<rect width="1480" height="570" fill="white"/>',
       '<style>text {font-family:"Noto Sans CJK JP","Yu Gothic",sans-serif;fill:#263c48;font-variant-numeric:tabular-nums}</style>']
    def text(x,y,t,size=14,place='start'):
        a.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{place}">{t}</text>')
    def line(x,y,xx,yy,color='#dee4e6',w=1):
        a.append(f'<line x1="{x}" y1="{y}" x2="{xx}" y2="{yy}" stroke="{color}" stroke-width="{w}"/>')
    def table(name):
        with (out/name).open(encoding='utf-8') as f:
            return list(csv.DictReader(f))
    sections=table('sections.csv')
    tone=table('tone.csv')
    text(20,33,'M01　眉間から内眼窩へ　|　同じ高さで奥行きと明度を読む',22)
    colors=['#516173','#bd4615']
    for j,title in enumerate(('第9稿','試案')):
        line(1165+140*j,24,1205+140*j,24,colors[j],3)
        text(1214+140*j,30,title,17)
    line(20,51,1460,51,'#adbdc5')
    for i,(x,caption) in enumerate(((12,'本人右　X +12 mm'),(0,'正中　X 0 mm'),(-12,'本人左　X −12 mm'))):
        left=20+490*i
        text(left+225,83,caption,18,'middle')
        text(left+4,111,'Z mm',13)
        text(left+140,111,'Y mm　前方 →',14,'middle')
        text(left+353,111,'目元の明度 L　明 →',14,'middle')
        def row(z):
            return (1706.-z)*17.+127.
        for z in (1706,1703,1700,1698,1696,1694,1691,1689,1686):
            y=row(z)
            text(left+38,y+5,z,13,'end')
            line(left+48,y,left+445,y,'#a4b4bd' if z in (1691,1694,1698) else '#e6ebed')
        for start,minimum,factor,ticks,keys,data in (
             (left+55,137,10.5,(137,143,149,154),('Y09_mm','Yfan_mm'),sections),
             (left+261,0,.75,(0,80,160,240),('L09','Lfan'),tone)):
            def col(v):
                return start+factor*(v-minimum)
            for tick in ticks:
                text(col(tick),488,tick,13,'middle')
                line(col(tick),127,col(tick),467)
            samples=[r for r in data if float(r['x_mm'])==x and 1686.<=float(r['z_mm'])<=1706.
                     and r.get('view','regular-eyes')=='regular-eyes']
            assert len(samples)==41
            for key,color in zip(keys,colors):
                xy=[(col(float(r[key])),row(float(r['z_mm']))) for r in samples]
                assert all(start<=X<=start+180 for X,_ in xy)
                pts=' '.join(f'{X:.3f},{Y:.3f}' for X,Y in xy)
                a.append(f'<polyline points="{pts}" stroke="{color}" stroke-width="2.2" fill="none" stroke-linejoin="round"/>')
        if i<2:
            line(left+465,75,left+465,491,'#d4dde2')
    line(20,504,1460,504,'#adbdc5')
    text(20,528,'縦軸は共通で0.5 mm刻み。奥行きは横10.5 px/mm・縦17 px/mm。グラフ上の角度は実角度と異なる。')
    text(20,552,'明度は通常材・正面の目元864 pxで、投影点の周囲5×5画素の中央値。明暗には眉の無彩色属性も含む。')
    a.append('</svg>')
    (out/'profiles.svg').write_text('\n'.join(a)+'\n',encoding='utf-8')


if __name__=='__main__':
    diagram(Path(sys.argv[1]))
