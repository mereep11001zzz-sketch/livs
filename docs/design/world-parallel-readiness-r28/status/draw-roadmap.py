from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
P=Path(__file__).parent
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
def f(s):return ImageFont.truetype(font,s)
W,H=1400,880
im=Image.new('RGB',(W,H),'#f1f5f9');d=ImageDraw.Draw(im)
def text(x,y,t,s=26,c='#1c3045'):d.text((x,y),t,font=f(s),fill=c)
def card(x,y,w,h,title,subtitle,now=False):
 d.rounded_rectangle((x,y,x+w,y+h),radius=18,fill='#e7f6f1' if now else '#ffffff',outline='#078b80' if now else '#cbd5e1',width=4 if now else 2)
 text(x+18,y+16,title,27,'#087d72' if now else '#233b52')
 text(x+18,y+62,subtitle,19)
text(50,38,'LIVS R28 ｜ 全体工程の現在地',42)
text(50,108,'採用済み設計と限定実証を分離する。完成率ではなく工程の位置を表示。',24)
stages=[('01｜体験設計','32章の採用・詳細度'),('02｜共通規格','18共通基盤・既決仕様'),('03｜世界成立','気候・供給・歴史等'),('04｜代表実証','身体・AI・接触・描画'),('05｜統合・最適化','全システム実行の成立'),('06｜製品・総合検証','実機・品質・遊びの合格')]
for i,(a,b) in enumerate(stages):
 x=50+(i%3)*440;y=170+(i//3)*138
 card(x,y,420,116,a,b,i in [2,3])
text(50,463,'R28で並行する7系統',32,'#087d72')
lanes=[('A 気候','精度を維持した演算改善'),('B 供給','成果・到着と資源解放'),('C 身体','再載荷・減荷・解除の連続性'),('D 実エンジン','成果後支持・安全解放'),('E1 AI','独立権限・判断・規模'),('E2 描画','同じ物体/画素・実測Depth'),('E3 CPU物理','厳密状態変更台帳・衝突候補')]
for i,(a,b) in enumerate(lanes):
 row=i//4;col=i%4;x=50+col*337;y=520+row*123
 d.rounded_rectangle((x,y,x+320,y+105),radius=12,fill='#fff',outline='#c7d7da',width=2)
 text(x+14,y+12,a,27,'#087d72');text(x+14,y+56,b,18)
text(50,785,'未成立：全球気候・本番5億人・実人体・製品3D/FPS・99不足の正式閉鎖',22,'#ad3947')
text(50,826,'限定実測・失敗・原本・再現条件をGitHubに固定。',20)
im.save(P/'LIVS-R28-roadmap.png')
