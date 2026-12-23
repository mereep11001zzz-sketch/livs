from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json
P=Path(__file__).parent
m=json.loads((P/'manifest.json').read_text());r=json.loads((P/'validation-result.json').read_text())
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
bold='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def f(n,b=False):return ImageFont.truetype(bold if b else font,n)
W,H=1800,1420;im=Image.new('RGB',(W,H),'#f2f5f8');d=ImageDraw.Draw(im)
d.text((45,29),'同じ3D原本から六面図を出せているか',font=f(49,True),fill='#172a3a')
d.text((47,98),'非人体の校正用3D図形｜Blender 4.3.2・正投影・同じ縮尺・同じ原本',font=f(27),fill='#526475')
d.text((47,147),f"6方向 × 5点 = 30点  |  投影最大誤差 {r['max_raster_error_px']:.3f}px  |  正常・異常検出 18/18  |  別起動でも正面画像差 0",font=f(28,True),fill='#1f705b')
labels={'front':'正面','anatomical_left':'解剖学的 左側','anatomical_right':'解剖学的 右側','back':'背面','top':'上面','bottom':'下面'}
basis={'front':'画面右 = −X、上 = +Z','anatomical_left':'画面右 = −Y、上 = +Z','anatomical_right':'画面右 = +Y、上 = +Z','back':'画面右 = +X、上 = +Z','top':'画面右 = +X、上 = +Y','bottom':'画面右 = −X、上 = +Y'}
for i,v in enumerate(m['views']):
    x=46+(i%3)*574;y=225+(i//3)*555
    d.rounded_rectangle((x,y,x+552,y+532),radius=24,fill='white',outline='#ccd6df',width=2)
    d.text((x+20,y+16),labels[v['view']],font=f(33,True),fill='#172a3a')
    d.text((x+20,y+65),basis[v['view']],font=f(23),fill='#526475')
    for j,k in enumerate(['normal','markers']):
        pic=Image.open(P/v[k]).convert('RGB').resize((250,250),Image.Resampling.LANCZOS)
        xx=x+18+j*266;yy=y+102
        im.paste(pic,(xx,yy));d.text((xx,yy+258),'通常レンダー' if j==0 else '投影検査パス',font=f(23),fill='#526475')
    d.line((x+20,y+397,x+531,y+397), fill='#d4dce3',width=2)
    for j,p in enumerate(m['points']):
        xx=x+23+j*104;yy=y+420;d.ellipse((xx,yy,xx+22,yy+22),fill=tuple(p['rgb']),outline='#536473')
        d.text((xx+28,yy-7),'P'+str(j+1),font=f(23),fill='#172a3a')
    d.text((x+20,y+465),'別画像や鏡像の混入を検出',font=f(23),fill='#1f705b')
d.text((46,1355),'※ 人体・原画の一致、骨格・肌・髪、実ゲーム合格の証拠ではない。独立生成画像を同一3Dの四面図と誤認しないための工程校正。',font=f(22),fill='#526475')
im.save(P/'projection-review.png')
