# Compare generated drawings as image-plane evidence only. No medical measurements.
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import csv
p=Path(__file__).resolve().parent
F='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
def font(n):return ImageFont.truetype(F,n,index=0)
navy='#163543'; muted='#526b76'; teal='#037f83'; orange='#b9662d'
# top and chin manually identified on front image at source scale. +/-3 px reading uncertainty each endpoint.
# front panel width 384 px. source image 1536x1024.
v={'M01':[(132,435,573,937),(132,435,590,884)], 'F01':[(135,456,568,941),(135,456,589,890)]}
with (p/'image-ratio-review.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['individual','revision','skin_head_top_px','skin_chin_px','skull_top_px','skull_mandible_bottom_px','skin_head_height_px','skull_height_px','ratio_skull_to_skin','uncertainty','status'])
 for id,vals in v.items():
  for i,(a,b,c,d) in enumerate(vals,1):
   w.writerow([id,f'R0{i}',a,b,c,d,b-a,d-c,round((d-c)/(b-a),3),'approx +/-3px per endpoint; artwork only','REJECT_TOO_LARGE' if i==1 else 'DRAFT_NOT_VALIDATED'])
im=Image.new('RGB',(1450,1510),'#f5f7f7');dr=ImageDraw.Draw(im)
dr.text((35,22),'LIVS｜頭蓋・顎　初稿→修正版の画像比較',font=font(34),fill=navy)
dr.text((35,77),'同じ原画像の画素尺度で比較。実際の骨寸法ではない。頭頂から顎下までを概算。',font=font(23),fill=muted)
for row,(id,vals) in enumerate(v.items()):
 y0=130+row*640
 dr.text((32,y0),id+(' 男性' if id=='M01' else ' 女性'),font=font(30),fill=teal)
 for j,(label,rev,sk) in enumerate([('体表 R02',2,False),('頭蓋 R01（却下）',1,True),('頭蓋 R02（候補）',2,True)]):
  x=35+465*j
  dr.text((x,y0+50),label,font=font(25),fill=orange if j==1 else navy)
  src=Image.open(p/f'{id}-cranial-r0{rev}.png').convert('RGB')
  a,b,c,d=vals[rev-1];top,bot=(c,d) if sk else (a,b)
  # native pixel scale, with a common top baseline; no resizing of the content
  crop=src.crop((0,top-11,383, min(bot+14,1010)))
  im.paste(crop,(x,y0+104))
  yy=y0+115
  dr.line((x+398,yy,x+398,yy+bot-top),fill=teal,width=3)
  for vy in [yy,yy+bot-top]:dr.line((x+390,vy,x+407,vy),fill=teal,width=3)
  h=bot-top
  dr.text((x,y0+505),str(h)+' px',font=font(25),fill=navy)
  if sk:dr.text((x,y0+547),f'体表比 {h/(b-a)*100:.1f}%',font=font(25),fill=orange if rev==1 else teal)
  else:dr.text((x,y0+547),'頭頂～顎下',font=font(25),fill=muted)
dr.text((35,1420),'R02では頭蓋が体表より小さくなった。ただし眼窩・顎関節・後頭部の3D整合は未確認。',font=font(20),fill=navy)
dr.text((35,1460),'原画・他方向との同一性、骨と軟部組織の厚み、歯列・顎の動きは別途検証必須。',font=font(20),fill=muted)
im.save(p/'cranial-scale-comparison.png')
