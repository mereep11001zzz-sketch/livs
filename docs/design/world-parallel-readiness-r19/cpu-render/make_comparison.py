#!/usr/bin/env python3
"""Render evidence only: native endpoint PPM + independent projected bounds."""
import json,csv,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
C=Path(sys.argv[1]); regions=Path(sys.argv[2]);out=Path(sys.argv[3]);label=sys.argv[4]
rows=[r for r in csv.DictReader(regions.open()) if int(r['scenario'])==0]
ticks=[int(r['tick']) for r in rows];lo,hi=min(ticks),max(ticks)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',22)
small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',16)
cap=Image.new('RGB',(1320,552),(19,27,36));d=ImageDraw.Draw(cap)
d.text((20,15),'LIVS R19 | CPU native two-Liv two-object geometry',font=font,fill='white')
d.text((20,48),label,font=small,fill='#b4c4d6')
for i,(tick,name) in enumerate(((lo,'first'),(hi,'last'))):
 im=Image.open(C/f'render-{name}.ppm').convert('RGB')
 # native frame assumption 640×400; preserve exact full image geometry, overlay analytical bounds only
 overlay=ImageDraw.Draw(im);col={'A':'#ffd08a','B':'#87edaa','Aya':'#78d4c2','Ren':'#e8b059'}
 for r in rows:
  if int(r['tick'])!=tick:continue
  a=tuple(float(r[k]) for k in ('xmin','ymin','xmax','ymax'));c=col[r['object']]
  overlay.rectangle(a,outline=c,width=2);overlay.text((a[0],a[1]-14),r['object'],font=small,fill=c)
 x=15+i*650;cap.paste(im,(x,78));d.text((x,488),f'{name.upper()} | actual committed tick {tick}',font=small,fill='white')
 d.text((x,510),'A / B / Aya / Ren outlines: independently projected OBB, not extra geometry',font=small,fill='#b4c4d6')
cap.save(out)
