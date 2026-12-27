from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import hashlib,json
P=Path(__file__).parent
srcs={hashlib.sha256(p.read_bytes()).hexdigest():p.stem.removeprefix('candidate-') for p in (P.parent/'w139-body').glob('candidate-*.npz')}
rows=[('旧M',P/'fast-wide-M.png'),('旧O',P/'fast-wide-O.png'),('旧Q',P/'fast-wide-Q.png')]
for m in json.loads((P/'fast-map.json').read_text())['wide'][3:]:
 rows.append(('新'+srcs[m['source_sha256']],P/(m['label']+'.png')))
out=Image.new('RGB',(1800,len(rows)*474),(15,30,43));draw=ImageDraw.Draw(out)
font=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',20)
for i,(l,p) in enumerate(rows):
 im=Image.open(p).convert('RGB');out.paste(im,(0,i*474));draw.rectangle((0,i*474,1800,i*474+36),fill=(15,30,43));draw.text((10,i*474+4),l+' ｜同一正投影・原点・光源　（局所試作）',font=font,fill='white')
out.save(P/'WORLD139-matched-wide.jpg',quality=94,subsampling=0)
(P/'board-source.json').write_text(json.dumps([{ 'label':l,'file':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for l,p in rows],indent=2,ensure_ascii=False))
