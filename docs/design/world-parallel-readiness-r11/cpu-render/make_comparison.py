from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,sys
r=Path(__file__).resolve().parent;c=Path(sys.argv[1])
a=json.loads((r/'results/actual-native-budget.json').read_text())['profiles']
b=json.loads((r/'results/independent-native-budget.json').read_text())['profiles']
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def f(n):return ImageFont.truetype(font,n,index=0)
im=Image.new('RGB',(1460,1320),'#14232c');d=ImageDraw.Draw(im)
d.text((35,18),'LIVS R11 | 実エンジンのCPU時間予算',font=f(38),fill='#edf8ff')
d.text((35,73),'AI経路・Jolt接触・描画・記録を同じ確定tickで計測｜外部GPUなし',font=f(23),fill='#c3d8e5')
d.text((35,117),'R11実場面（箱2個・診断カプセルと箱・家具・リヴ球）',font=f(22),fill='#7ee7c5')
for x,n in ((35,'first'),(755,'last')):
 p=Image.open(c/'A-alt78'/f'render-{n}.ppm');im.paste(p,(x,150));d.text((x,552),'初期状態' if n=='first' else '終端状態',font=f(22),fill='#d4e6f0')
# mean stage share of actual candidate on profile one
p=a['perf-one']['cpu'];y=596
d.text((35,y),'1フレーム/実tick：CPU平均 1.047 ms（273 tick）',font=f(25),fill='#7ee7c5')
stages={'render':'描画','occupancy':'占有照会','route':'経路','authority':'権限・移動','physics':'物理','feedback':'学習','commit':'記録'}
colors={'render':'#3bc9a4','occupancy':'#3d84bf','route':'#6b9ada','authority':'#c99b48','physics':'#e5c46d','feedback':'#a185d1','commit':'#85949c'}
x=35
for s,n in stages.items():
 w=round(1380*p['stage_share_by_total'][s]);d.rectangle((x,y+42,x+w,y+79),fill=colors[s]);x+=w
for i,(s,n) in enumerate(stages.items()):
 xx=35+(i%4)*345;yy=y+91+(i//4)*32
 d.rectangle((xx,yy+3,xx+20,yy+22),fill=colors[s]);d.text((xx+28,yy),f'{n} {p["stage_share_by_total"][s]*100:.1f}%',font=f(18),fill='#dfeef5')
# matched full/candidate comparisons with primary and repeat
y=790;d.text((35,y),'候補 vs 全描画：実tickのCPU平均（小さいほど速い）',font=f(25),fill='#7ee7c5')
pairs=[('固定視点','perf-one','perf-full'),('短く切替','perf-switch','perf-full-switch'),('連続移動','perf-continuous','perf-full-continuous')]
for i,(label,u,v) in enumerate(pairs):
 yy=y+45+i*122;d.text((35,yy),label,font=f(22),fill='#eaf5fa')
 q=a[u]['cpu']['total_ms']['mean'];z=a[v]['cpu']['total_ms']['mean'];rq=b[u]['cpu']['total_ms']['mean'];rz=b[v]['cpu']['total_ms']['mean']
 scale=480/1.8
 xx=250
 for k,val,col in [(0,z,'#647985'),(1,q,'#3bc9a4')]:d.rectangle((xx,yy+5+k*26,xx+round(scale*val),yy+23+k*26),fill=col)
 d.text((xx+490,yy),f'全 {z:.3f} / 候補 {q:.3f} ms',font=f(21),fill='#e5f3fa')
 d.text((xx+490,yy+34),f'別ビルド  全{rz:.3f} / 候補{rq:.3f}',font=f(18),fill='#bdd3de')
d.text((35,1219),'固定・切替で改善。連続移動は全描画が有利（未解決）／120FPSや製品規模は未検証。',font=f(21),fill='#e6f1f5')
d.text((35,1258),'灰＝全描画、緑＝候補。画面転送・音声・ネットワーク・全世界負荷は測定外。',font=f(18),fill='#bdd3de')
im.save(r/'comparison.png',optimize=True)
