from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json,hashlib
P=Path(__file__).parent;W=P.parent.parent
R=W/'recovered/w140/docs/design/world-skill-qualification-boundary-r01/w140-visual/body'
rows=[('旧T',R/'fast-wide-T.png'),('旧W',R/'fast-wide-X1.png')]+[(p.stem.replace('wide-candidate-','新'),p)for p in sorted(P.glob('wide-candidate-*.png'))]
out=Image.new('RGB',(1800,len(rows)*474),(15,30,43));draw=ImageDraw.Draw(out);font=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',20)
for i,(l,p) in enumerate(rows):
 out.paste(Image.open(p),(0,i*474));draw.rectangle((0,i*474,1800,i*474+36),fill=(15,30,43));draw.text((10,i*474+4),l+' ｜同一正投影・原点・光源（局所試作・外観不合格）',font=font,fill='white')
out.save(P/'WORLD141-matched-wide.jpg',quality=94,subsampling=0);(P/'board-map.json').write_text(json.dumps([{'label':l,'path':str(p.relative_to(W)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for l,p in rows],indent=2,ensure_ascii=False))
