from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json
P=Path(__file__).parent;r=json.loads((P/'result.json').read_text())
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';bold='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def f(n,b=False):return ImageFont.truetype(bold if b else font,n)
im=Image.new('RGB',(1800,1220),'#eef3f6');d=ImageDraw.Draw(im)
ink='#183043';muted='#526b7b';teal='#207c78';gold='#b76a27'
def card(box,title,lines,color=teal):
 d.rounded_rectangle(box,radius=22,fill='white',outline='#c6d5de',width=2);x,y,w,h=box
 d.text((x+20,y+17),title,font=f(30,True),fill=color)
 for i,line in enumerate(lines):d.text((x+20,y+70+i*38),line,font=f(24),fill=ink)
def arrow(x,y,ex,ey,color=muted):
 d.line((x,y,ex,ey),width=5,fill=color)
 import math
 ang=math.atan2(ey-y,ex-x);l=15
 d.polygon([(ex,ey),(ex-l*math.cos(ang-.5),ey-l*math.sin(ang-.5)),(ex-l*math.cos(ang+.5),ey-l*math.sin(ang+.5))],fill=color)
d.text((44,26),'リヴが同じ目的でも違う行動をする仕組み',font=f(49,True),fill=ink)
d.text((45,96),'設計用・人工状態試験（実際のLIVSゲームではない）｜同じ物理・異なる身体/価値観/経験',font=f(27),fill=muted)
for i,(title,lines) in enumerate([('認識・知識',['見た情報だけ保持','不明／誤認も別管理']),('目的・個性',['本人の意図または指示','利用可能な手段を選択']),('成立条件',['身体・道具・場所','注意力・占有・権限']),('実際の行為',['接触・負荷・時間','失敗なら再計画']),('結果・記録',['世界の変化を確定','本人が知る内容も更新'])]):
 x=44+i*349;card((x,175,x+315,340),title,lines)
 if i<4:arrow(x+316,257,x+347,257)
d.text((45,360),'同じ8kgの物体を棚へ移動（人工の力・制約。人体の実測ではない）',font=f(31,True),fill=ink)
names={'A':('A：力がある・速さ重視','100N','直接運ぶ','3段階・疲労12'),'B':('B：力が弱い・速さ重視','40N','台車を使う','4段階・疲労4'),'C':('C：力がある・慎重','100N','自分で台車を選ぶ','Aと同じ力・異なる選択')}
for j,k in enumerate(['A','B','C']):
 x=44+j*574;title,force,choice,note=names[k]
 card((x,426,x+555,650),title,[f'人工の力上限：{force}',f'選択：{choice}',f'比較：{note}'],color=teal if k=='A' else gold if k=='B' else '#596c9f')
d.text((45,670),'成立させるのは選択ではなく、共通ルールの検査',font=f(31,True),fill=ink)
card((44,731,600,962),'同時行動',['運ぶ＋話す → 両立','運ぶ＋別の把持 → 手が競合','運ぶ＋集中作業 → 注意力超過'])
card((618,731,1174,962),'未認識・失敗',['未見の物体 → まず観察','誤った重さの推測 → 失敗','再観察 → 別の手段へ'])
card((1192,731,1752,962),'時間・保存・復旧',['時間は同時行動でも一回だけ','省略中の重大事象 → 中断','保存後も同じ履歴から再開'])
d.rounded_rectangle((44,991,1752,1138),radius=22,fill='#dcefed')
d.text((70,1013),f"人工データの試験 {r['pass']}/{r['total']} 通過",font=f(42,True),fill='#176d68')
d.text((70,1075),'新規物体ID、力/性格差、資源競合、途中失敗、世界時計、重複命令、再開を確認。実際の3D動作・物理・会話・性能は未検証。',font=f(24),fill=ink)
d.text((46,1168),'※ A〜Cは人工の個体。力や疲労の値はやり方を検査するための仮定であり、採用ゲームパラメータではない。',font=f(22),fill=muted)
im.save(P/'action-review.png')
