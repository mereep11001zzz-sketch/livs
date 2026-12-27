from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import hashlib,json
P=Path(__file__).parent
srcs={hashlib.sha256(p.read_bytes()).hexdigest():p.stem[-1] for p in (P.parent/'w138-body').glob('candidate-[MNOPQ].npz')}
rows=[('旧H',P.parent/'w137-reference/fast-wide-H.png'),('旧J',P.parent/'w137-reference/fast-wide-J.png'),('旧K',P/'fast-wide-K.png'),('旧L',P/'fast-wide-L.png')]
for m in json.loads((P/'fast-map.json').read_text())['wide'][2:]:
 rows.append(('新'+srcs[m['source_sha256']],P/(m['label']+'.png')))
out=Image.new('RGB',(1800,len(rows)*474),(15,30,43));draw=ImageDraw.Draw(out)
font=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',20)
for i,(l,p) in enumerate(rows):
 im=Image.open(p).convert('RGB');out.paste(im,(0,i*474));draw.rectangle((0,i*474,1800,i*474+36),fill=(15,30,43));draw.text((10,i*474+4),l+' ｜同一正投影・原点・光源　（局所試作）',font=font,fill='white')
out.save(P/'WORLD138-matched-wide.jpg',quality=94,subsampling=0)
