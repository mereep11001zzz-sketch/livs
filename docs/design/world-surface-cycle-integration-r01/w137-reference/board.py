from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).parent
files=['fast-wide-H.png','fast-wide-J.png','fast-wide-X1.png','fast-wide-X2.png']
out=Image.new('RGB',(1800,4*474),(15,30,43));draw=ImageDraw.Draw(out)
font=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',20)
for i,(l,p) in enumerate(zip(['旧H','旧J','新K','新L'],files)):
 im=Image.open(P/p).convert('RGB');out.paste(im,(0,i*474));draw.rectangle((0,i*474,1800,i*474+36),fill=(15,30,43));draw.text((10,i*474+4),l+' ｜同一正投影・原点・光源　（局所試作、外観不合格）',font=font,fill='white')
out.save(P/'WORLD137-matched-wide.jpg',quality=94,subsampling=0)
