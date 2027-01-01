from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,sys
r=Path(__file__).resolve().parent;c=Path(sys.argv[1]);a=json.loads((r/'results/actual-native-budget.json').read_text())['profiles'];b=json.loads((r/'results/independent-native-budget.json').read_text())['profiles']
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def f(n):return ImageFont.truetype(font,n,index=0)
im=Image.new('RGB',(1460,1330),'#14232c');d=ImageDraw.Draw(im)
d.text((35,16),'LIVS R12 | 適応CPU描画・実行時間',font=f(38),fill='#eef8ff')
d.text((35,72),'固定/短い切替→キャッシュ ／ 6連続変化→全描画 ／ 2安定で復帰',font=f(23),fill='#c0d8e5')
d.text((35,118),'同じ確定状態、表示材質の違い（物理材質・物体IDは変更しない）',font=f(22),fill='#7ee7c5')
for x,n,label in ((35,'A-alt78','通常色'),(755,'validate-style','表示材質変更（物理は同一）')):
 p=Image.open(c/n/'render-last.ppm');im.paste(p,(x,150));d.text((x,553),label,font=f(20),fill='#dfeef5')
y=596;d.text((35,y),'実ネイティブ検証 2,716描画：同じ表示条件のRGB・深度差0',font=f(25),fill='#7ee7c5')
d.text((35,y+42),'連続カメラ415描画の内訳：候補6 / 全描画409（同じtickの再描画も制御）',font=f(22),fill='#eaf5fa')
x=35;w=1380;d.rectangle((x,y+78,x+round(w*6/415),y+112),fill='#3bc9a4');d.rectangle((x+round(w*6/415),y+78,x+w,y+112),fill='#647985')
d.text((35,y+124),'緑＝候補キャッシュ入口　灰＝正規全面描画入口',font=f(19),fill='#c5d9e4')
y=789;d.text((35,y),'実414確定tickの総CPU平均（ms/tick）｜小さいほど速い',font=f(25),fill='#7ee7c5')
pairs=[('固定画角','perf-auto-fixed','perf-full-fixed'),('短く切替','perf-auto-switch','perf-full-switch'),('連続移動','perf-auto-continuous','perf-direct-continuous')]
for i,(label,u,v) in enumerate(pairs):
 yy=y+47+i*117;d.text((35,yy),label,font=f(22),fill='#eaf5fa')
 q=a[u]['cpu']['total_ms']['mean'];z=a[v]['cpu']['total_ms']['mean'];rq=b[u]['cpu']['total_ms']['mean'];rz=b[v]['cpu']['total_ms']['mean']
 xx=250;scale=450/3.5
 for k,val,col in [(0,z,'#647985'),(1,q,'#3bc9a4')]:d.rectangle((xx,yy+5+k*27,xx+round(scale*val),yy+23+k*27),fill=col)
 baseline='直接候補' if i==2 else '全描画'
 d.text((xx+480,yy),f'{baseline} {z:.3f} / 適応 {q:.3f} ms',font=f(20),fill='#e5f3fa')
 d.text((xx+480,yy+32),f'別ビルド {baseline}{rz:.3f} / 適応{rq:.3f}',font=f(18),fill='#bdd3de')
d.text((35,1212),'固定・短い切替は改善。連続移動の自動経路は成立するが、直接候補より遅い場合が残る。',font=f(20),fill='#e6f1f5')
d.text((35,1251),'製品FPS、全世界負荷、Windows、画面転送・音声・ネットワークは未検証。',font=f(18),fill='#bdd3de')
im.save(r/'comparison.png',optimize=True)
