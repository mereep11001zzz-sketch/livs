from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json
P=Path(__file__).parent;r=json.loads((P/'probe-result.json').read_text())
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';bold='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def f(n,b=False):return ImageFont.truetype(bold if b else font,n)
im=Image.new('RGB',(1800,1180),'#edf2f6');d=ImageDraw.Draw(im)
ink='#193043';muted='#536977';good='#217a64';bad='#a34735';amber='#a47321'
d.text((45,26),'Blenderで作れても、現行LIVSエンジンが読めるとは限らない',font=f(43,True),fill=ink)
d.text((45,94),'非人体の校正用GLBを12種類実出力｜Khronos Validator と固定版の現行ローダーを別検査',font=f(26),fill=muted)
d.rounded_rectangle((45,148,1755,252),radius=20,fill='#dcefed')
d.text((70,168),'形式検査：12/12 エラー0　　現行ローダー：6受理・6拒否　　技術試験：17/17',font=f(35,True),fill=good)
d.text((70,216),'17/17は「想定した対応・非対応を検出した」という意味。ゲーム完成率ではない。',font=f(22),fill=muted)
rows=[
('静止・無地','受理','基準形状の読み込み'),
('骨2本・ルートスキン','受理','名前に依存した簡易動作のみ'),
('骨2本・親付き','受理','Validator警告1件'),
('金属度・粗さだけ変更','受理※','色出力同じ・質感機能未対応'),
('通常軸・補正軸','受理×2','前向き軸の違いは別検査'),
('表情用モーフ（疎／密）','拒否×2','顔/体表変形に必要'),
('テクスチャ','拒否','肌・髪・衣服の質感に必要'),
('アニメーション','拒否','クリップの読み込みなし'),
('半透明','拒否','髪や材質の表現に影響'),
('全機能を組み合わせ','拒否','Blender再読込では構造保持')]
x0=45;y0=272;w=1080;h=650
d.rounded_rectangle((x0,y0,x0+w,y0+h),radius=18,fill='white',outline='#c9d6e0',width=2)
d.text((x0+22,y0+15),'機能別の現行境界',font=f(30,True),fill=ink)
for i,(name,s,reason) in enumerate(rows):
 y=y0+65+i*57
 d.line((x0+25,y+50,x0+w-22,y+50),fill='#e3e9ee',width=1)
 d.text((x0+24,y),name,font=f(24),fill=ink)
 d.text((x0+425,y),s,font=f(24,True),fill=bad if '拒否' in s else amber if '※' in s else good)
 d.text((x0+600,y),reason,font=f(23),fill=muted)
x=1150;y=272;d.rounded_rectangle((x,y,1755,922),radius=18,fill='white',outline='#c9d6e0',width=2)
d.text((x+24,y+15),'軸も実ファイルで検査',font=f(30,True),fill=ink)
d.text((x+24,y+64),'設計座標：右 +X／前 +Y／上 +Z',font=f(24),fill=muted)
d.rounded_rectangle((x+23,y+114,1730,y+260),radius=12,fill='#f7e8e2')
d.text((x+42,y+126),'Blenderの既定GLB出力',font=f(27,True),fill=bad)
d.text((x+42,y+170),'右 +X　前 −Z　上 +Y',font=f(29),fill=ink)
d.text((x+42,y+216),'ライフシムの向きと合わない恐れ',font=f(22),fill=bad)
d.rounded_rectangle((x+23,y+280,1730,y+426),radius=12,fill='#e4f1ed')
d.text((x+42,y+292),'校正で180°の回転を適用',font=f(27,True),fill=good)
d.text((x+42,y+336),'右 −X　前 +Z　上 +Y',font=f(29),fill=ink)
d.text((x+42,y+382),'glTFの基準向きと一致',font=f(23),fill=good)
d.text((x+24,y+455),'変換を一箇所で記録・試験。',font=f(24),fill=ink)
d.text((x+24,y+495),'原本の形状を鏡像にしない。',font=f(24),fill=ink)
d.text((x+24,y+535),'本番人体に適用する条件は',font=f(24),fill=muted)
d.text((x+24,y+575),'歩く方向・接地・リグで再検証。',font=f(24),fill=muted)
d.rounded_rectangle((45,944,1755,1112),radius=18,fill='#e3eafa')
d.text((70,963),'次の実装で必要なことが、具体的に分かった',font=f(35,True),fill='#365080')
d.text((70,1019),'モーフ・テクスチャ/PBR・半透明・アニメーション・リグと座標を独自エンジン側に設計し、',font=f(27),fill=ink)
d.text((70,1062),'同じ原本をWindows実ゲームで比較。現在はローダーとBlenderのみの校正。人体とゲームは未検証。',font=f(25),fill=ink)
d.text((45,1140),'※ PBRの係数を持つGLBを受理しても、係数を正しく表示する証拠ではない。3件のValidator警告は別記録。',font=f(22),fill=muted)
im.save(P/'transfer-review.png')
