from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
W,H=1680,1170
im=Image.new('RGB',(W,H),'#f2f5f8');d=ImageDraw.Draw(im)
def font(s,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',s,index=0)
def txt(x,y,s,size=24,c='#202938',b=False):d.text((x,y),s,font=font(size,b),fill=c)
def box(x,y,w,h,heading,lines,accent='#487ca2',fill='#fff'):
 d.rounded_rectangle((x,y,x+w,y+h),radius=18,fill=fill,outline='#ced9e4',width=2);d.rounded_rectangle((x+16,y+18,x+24,y+h-18),radius=4,fill=accent);txt(x+38,y+20,heading,30,accent,True)
 for i,v in enumerate(lines):txt(x+38,y+68+38*i,v,23)
def arrow(x,y,z):d.line((x,y,x,z-12),fill='#567081',width=5);d.polygon([(x-10,z-14),(x+10,z-14),(x,z)],fill='#567081')
txt(55,30,'LIVS  |  WORLD129 統合ロードマップ',45,'#162c40',True)
txt(57,94,'採用済みの設計方針と、実物・実ゲームでの合格は別。進捗率は推定しない。',24)
box(56,150,1568,146,'共通契約（設計候補）',['世界座標・単位・個体/物/場所ID・時刻・行為・知覚・権限・保存','既存設計を保持し、各担当の検証入力・出力を同じキーで接続する'], '#376d8c')
for x in [300,840,1380]:arrow(x,296,344)
box(56,344,488,310,'01｜ヒトリヴ',['原画採用・人体3D未合格','G2a P0の外観を再検証','体格差 → 関節・筋力 → 動作','肌・顔・髪・衣服と実物照合','独自エンジンで操作・保存'], '#b35b40')
box(596,344,488,310,'02–03｜自然・物・場所',['177国域・397拠点は候補','全球気候・生態・供給未確定','都市・施設・交通の数値試験','代表国、物・建物の原本','形状・物性・機能・接触検査'], '#3a8063')
box(1136,344,488,310,'04–06｜生活・社会',['生活の代表往復試験あり','職員資格と本人の意思は別','国・歴史・文化・ブランド','行動・取引・社会・自律','時間・地域移管・永続化'], '#6b619d')
for x in [300,840,1380]:arrow(x,654,710)
box(56,710,1568,154,'統合街区の完成ゲート',['同じリヴが、同じ世界時計・物・場所・個体IDで生活、仕事、移動、休息、交流、保存を行う。','代表試験で機能を成立させる。全世界のコンテンツ量産は別工程。'], '#2b6070')
arrow(840,864,910)
box(56,910,1568,180,'ゲームとしての独立合格',['独自エンジン Build → 起動 → 描画/操作 → 数値/動画 → Windows試遊 → FPS/負荷 → 本人承認','P0旧配布の合格・Cloudの小規模技術試験・設計資料の保存だけでは本編完成としない。','12/25方針：全章の実装入力と合格条件を統合後、制作再開は別承認。'], '#b35b40')
txt(57,1115,'基準: fcc789d9 の固定資料集・WORLD128 / WORLD129 設計検証',21,'#647587')
im.save(Path(__file__).parent/'LIVS-WORLD129-roadmap.png')
