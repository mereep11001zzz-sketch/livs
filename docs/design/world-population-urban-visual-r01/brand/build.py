#!/usr/bin/env python3
"""Build original, editable W104 identity and product-form proposal SVGs. No source media imported."""
import json, math, hashlib, subprocess, sys, re
from pathlib import Path
from xml.sax.saxutils import escape
from xml.etree import ElementTree as ET
from collections import Counter
OUT=Path(__file__).parent
SRC=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp/livs-w103-brand-refs')
ORIG=json.loads((SRC/'W78-source.json').read_text())
REF=json.loads((SRC/'source-register.json').read_text())
LINKS=json.loads((SRC/'brand-reference-links.json').read_text())
SRC_SHA={'W78-source.json':'9fcc43888bfafc608b4940183a4817a252c2a3775e0f0ee56747beb246a4c2b8','source-register.json':'c986a45aceb74786a97f4a9704fc62e260c07d067cf535b262a1c70f79f48a98','brand-reference-links.json':'0ffa90146e441d9d4e6cabdfdce461278f8fda13b793f1a4b7e50f0de6a3e027'}
for k,v in SRC_SHA.items():
 assert hashlib.sha256((SRC/k).read_bytes()).hexdigest()==v, k
B={r['id']:r for r in ORIG}; R={r['scope_id']:r for r in REF}
LV={'G01':{'cat':'端末','mark':'角を持つ二重の視野','palette':['#124948','#C6DCCF','#E5EDE7'],'product':'Lira 1 | スマートフォン','dim':'74 × 152 × 9 mm（案）','parts':'画面・前後筐体・端子・交換単位','scale':[74,152,9], 'refdisplay':'Apple iPhone 16'},
'G06':{'cat':'交通','mark':'連続した路と乗降の節','palette':['#244863','#E3B259','#F2E9D7'],'product':'白路 K1 | 都市近郊車両','dim':'18.5 × 2.80 × 3.90 m（案）','parts':'車体・乗降口・連結・窓・台車','scale':[18500,2800,3900],'refdisplay':'Hitachi Rail Metro 10000'},
'G11':{'cat':'衣料','mark':'三つの糸をずらした織り目','palette':['#704C70','#C4A59E','#E8DCCF'],'product':'Everyday | ふだん着','dim':'身幅520／着丈680 mm（案）','parts':'身頃・袖・首・縫合・素材','scale':[520,680],'refdisplay':'無印良品 太番手Tシャツ'},
'L01':{'cat':'飲料','mark':'重なる凪と滴の水面','palette':['#20667B','#75BDC3','#ECF4E7'],'product':'澄波 | 500 mL 飲料','dim':'容量500 mL（既存）／幅66高210 mm（案）','parts':'容器・開封・内容・期限・ロット','scale':[66,210],'refdisplay':'サントリー 500 mL飲料'},
'G13':{'cat':'家具','mark':'組付け面と角の接続','palette':['#785F3D','#D5B584','#EAE0CE'],'product':'Frame | 組立机','dim':'1,100 × 620 × 735 mm（案）','parts':'天板・脚・棚・接合・工具','scale':[1100,620,735],'refdisplay':'IKEA MICKE'},
'G29':{'cat':'修理','mark':'欠けた部品を寄せる形','palette':['#994830','#E5B56E','#F0E5D9'],'product':'Luen Parts | 部品箱','dim':'箱250 × 165 × 45 mm（案）','parts':'部品ID・互換・返却・レシート','scale':[250,165,45],'refdisplay':'iFixit 修理ガイド'},
'G17':{'cat':'補助具','mark':'左右から支える開いた尾','palette':['#42694B','#B9CC9A','#E8EEDC'],'product':'Sequora Assist | 車いす候補','dim':'座幅430 mm／外幅660 mm（実測未）','parts':'座面・車輪・足置き・身体適合','scale':[430,660],'refdisplay':'Invacare Action 1 R'},
'G19':{'cat':'電力設備','mark':'三段の蓄積と一つの出力','palette':['#424F86','#A6ABDF','#E6E8F6'],'product':'Skjerva Store | 設備筐体','dim':'700 × 850 × 2,000 mm（案）','parts':'筐体・交換モジュール・保守・熱','scale':[700,850,2000],'refdisplay':'Tesla Megapack'},
'L11':{'cat':'地域医療','mark':'葉を囲む小さな灯り','palette':['#59694D','#D4B95E','#F1EFE0'],'product':'HATOBI | 受付・案内','dim':'案内板600 × 350 mm（案）','parts':'施設・受付・言語・予約・案内','scale':[600,350],'refdisplay':'日本医師会 医療案内'}}
IDS=list(LV)
assert set(IDS)<=set(B) and set(IDS)<=set(R)
# All marks are bespoke geometry. No company names or real logos imported.
def rect(x,y,w,h,fill,rx=0,stroke=None,sw=1,**attrs):
 d={'x':x,'y':y,'width':w,'height':h,'rx':rx,'fill':fill}
 if stroke:d.update(stroke=stroke,**{'stroke-width':sw})
 d.update(attrs)
 return '<rect '+ ' '.join(f'{k}="{escape(str(v))}"' for k,v in d.items())+'/>'
def line(x1,y1,x2,y2,c,sw=1,dash=None):
 return f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{c}" stroke-width="{sw}" stroke-linecap="round" fill="none"'+(f' stroke-dasharray="{dash}"' if dash else '')+'/>'
def path(d,f='none',stroke=None,sw=1):
 return f'<path d="{d}" fill="{f}"'+(f' stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round"' if stroke else '')+'/>'
def circle(x,y,r,f,stroke=None,sw=1):
 return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}"'+(f' stroke="{stroke}" stroke-width="{sw}"' if stroke else '')+'/>'
def ellipse(x,y,rx,ry,f,stroke=None,sw=1):
 return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{f}"'+(f' stroke="{stroke}" stroke-width="{sw}"' if stroke else '')+'/>'
def text(x,y,s,size=20,fill='#283432',weight=400, anchor='start',family='Noto Sans CJK JP',ls=0):
 return f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" letter-spacing="{ls}">{escape(str(s))}</text>'
def group(s, transform=''):return '<g'+(f' transform="{transform}"' if transform else '')+'>'+s+'</g>'
def mark(id,c,a=None):
 a=a or c
 if id=='G01':
  return path('M10 17L33 9 58 23 52 36 33 25 18 31 26 47 38 43 51 49 34 60 12 46Z',c)+path('M41 13L58 7 61 14 49 19Z',a)
 if id=='G06':
  return path('M8 40L21 19 36 12 57 12 57 24 40 24 30 29 25 39 43 39 48 34 60 34 54 48 21 48 16 55 8 55Z',c)+circle(48,54,6,a)
 if id=='G11':
  return path('M11 15L23 10 54 41 43 46Z',c)+path('M16 32L28 27 51 50 39 55Z',a)+path('M36 11L48 16 20 43 8 38Z',c)+path('M43 30L55 35 31 60 19 54Z',c)
 if id=='L01':
  return path('M5 34 Q19 24 34 29 Q47 36 59 29 L59 42 Q46 52 34 44 Q19 38 5 48Z',c)+path('M18 19L32 8 39 20 31 25Z',a)+path('M6 53Q20 45 32 51 Q47 60 58 51 L58 58Q45 65 31 59 Q19 53 6 60Z',c)
 if id=='G13':
  return path('M10 11H52V23H24V52H10Z',c)+path('M30 30H58V58H46V42H30Z',c)+circle(36,36,4,a)
 if id=='G29':
  return path('M8 11H29V23H20V44H32V56H8Z',c)+path('M40 8H58V55H36V43H46V20H40Z',c)+path('M25 30H43V37H25Z',a)
 if id=='G17':
  return path('M8 30Q15 16 26 21L32 29 38 21Q50 16 58 30L53 42 46 37 42 46 32 54 22 46 18 37 13 42Z',c)+circle(32,12,6,a)
 if id=='G19':
  return path('M8 44L18 38 43 38 56 48 46 55 18 55Z',c)+path('M8 28L18 22 43 22 56 32 46 39 27 33 18 39Z',c)+path('M8 13L18 7 43 7 56 17 46 24 27 18 18 24Z',a)
 if id=='L11':
  if a==c:
   return f'<path d="M13 10Q33 8 49 17L49 35Q48 50 33 59Q18 50 14 37Z M33 19Q24 26 27 36Q35 39 40 27Q40 22 33 19Z M31 41H35V48H31Z" fill="{c}" fill-rule="evenodd"/>'
  return path('M13 10Q33 8 49 17L49 35Q48 50 33 59Q18 50 14 37Z',c)+path('M33 19Q24 26 27 36Q35 39 40 27Q40 22 33 19Z',a)+path('M33 35L33 48','none',a,4)
 raise KeyError(id)
def markat(id,x,y,s,c=None,a=None):
 if c is None:c,a=LV[id]['palette'][:2]
 return group(mark(id,c,a),f'translate({x} {y}) scale({s/64})')
def lockup(id,x,y,s,mono=False):
 c=LV[id]['palette'][0] if not mono else '#202628'
 return markat(id,x,y,s,c,c if mono else LV[id]['palette'][1])+text(x+s+12,y+s*.68,B[id]['brand_en'],s*.34,c,700, family='Noto Sans CJK JP',ls=.8)
def svgfile(name,w,h,body,title,desc='Original LIVS design proposal; not approved'):
 root=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}"><title>{escape(title)}</title><desc>{escape(desc)}</desc>{body}</svg>'
 (OUT/name).write_text(root)
def exp(name,w=None):
 p=OUT/name
 args=['inkscape',str(p),'--export-type=png',f'--export-filename={p.with_suffix(".png")}']
 if w:args.append(f'--export-width={w}')
 subprocess.run(args,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
BG='#F5F3EE'; INK='#253632'; HAIR='#D8DFD8'; MUTED='#64756F'; WHITE='#FEFDFA'
def header(title,sub,w):
 return rect(0,0,w,140,BG)+text(50,55,'LIVS  /  WORLD104',22,'#637568',700,ls=2)+text(50,101,title,36,INK,700)+text(w-50,95,sub,19,MUTED,400,'end')
def footer(w,h):
 return line(50,h-45,w-50,h-45,HAIR,1)+text(50,h-18,'LIVS独自案・編集可能な2D設計図｜寸法と機能の実証／正式採用は未完了',17,MUTED)
# 9 identity cards in one board, each with primary, wordmark, palette, mono and actual test sized marks.
w,h=1860,1575; body=rect(0,0,w,h,BG)+header('ブランド識別・用途比較 / R01','実在の機能参照 → LIVS独自ブランド',w)
for n,id in enumerate(IDS):
 p=LV[id]; b=B[id]; c,a,t=p['palette']; x=50+(n%3)*590;y=150+(n//3)*455
 z=rect(0,0,580,440,WHITE,10,HAIR)+text(22,34,f"{id}  /  {p['cat']}  /  {b['country_id']}",17,MUTED,700,ls=.8)+text(22,65,p['refdisplay'],19,'#53685B',400)+text(22,94,'→ '+b['org_ja'],22,INK,700)
 z+=rect(22,112,536,144,t,8)
 z+=lockup(id,46,152,64)+text(122,229,b['brand_ja'],24,c,700)
 z+=text(22,287,p['mark'],18,INK,400)
 for j,s in enumerate([c,a,t]):
  z+=rect(22+j*100,304,92,34,s,4)+text(22+j*100,358,s,14,MUTED,500)
 z+=text(340,293,'単色・小サイズ',15,MUTED,500)
 for j,size in enumerate([32,24,16]):
  xx=342+j*60
  z+=rect(xx,302,49,45,'#F2F3EF',5)+markat(id,xx+(49-size)/2,305+(39-size)/2,size,'#253632','#253632')+text(xx+24,367,f'{size}px',13,MUTED,400,'middle')
 z+=line(22,380,558,380,HAIR)+text(22,411,p['product'],18,INK,700)+text(558,411,'候補 / 未採用',14,MUTED,400,'end')
 body+=group(z,f'translate({x} {y})')
 # Separate editable symbol and lockup files with no font-dependent symbol
 s=markat(id,12,14,84)+text(114,66,b['brand_en'],32,c,700,ls=.8)+text(114,96,b['brand_ja'],20,c)
 svgfile(f'{id}-identity.svg',530,112,s,f'{b["brand_en"]} identity proposal')
 svgfile(f'{id}-symbol.svg',64,64,mark(id,c,a),f'{b["brand_en"]} symbol proposal')
 svgfile(f'{id}-mono.svg',64,64,mark(id,'#253632','#253632'),f'{b["brand_en"]} monochrome symbol')
body+=footer(w,h); svgfile('identity-board.svg',w,h,body,'WORLD104 identity board');exp('identity-board.svg')
# Product render helpers. All diagrams are independently invented plan/side elevations with clear UI/label use, no image imports.
def dimh(x1,x2,y,label):
 return line(x1,y,x2,y,MUTED,1.2)+line(x1,y-6,x1,y+6,MUTED,1.2)+line(x2,y-6,x2,y+6,MUTED,1.2)+text((x1+x2)/2,y-8,label,16,MUTED,500,'middle')
def dimv(x,y1,y2,label):
 return line(x,y1,x,y2,MUTED,1.2)+line(x-5,y1,x+5,y1,MUTED,1.2)+line(x-5,y2,x+5,y2,MUTED,1.2)+group(text(0,0,label,15,MUTED,500,'middle'),f'translate({x-10} {(y1+y2)/2}) rotate(-90)')
def product(id):
 p=LV[id]; c,a,t=p['palette']; s=''
 if id=='G01':
  # Front/rear proportional 74 x152 (122×250 scaled), back offset camera panel original.
  for xx,back in [(94,False),(282,True)]:
   s+=rect(xx,50,122,250,'#384B47',15)+rect(xx+3,53,116,244,c if back else '#0D2425',12)
   if back:
    s+=rect(xx+15,65,42,84,'#A1BEAA',8)+circle(xx+36,83,13,'#182C29',a,2)+circle(xx+36,113,11,'#182C29',a,2)+circle(xx+36,136,4,t)
    s+=markat(id,xx+50,194,22,t,t)+text(xx+61,234,'LIRA 1',10,t,700,'middle',ls=.7)
    s+=line(xx+14,286,xx+108,286,a,1)
   else:
    s+=rect(xx+8,58,106,234,'#AFCAB9',9)+path(f'M{xx+8} 234L{xx+60} 155 {xx+114} 206V292H{xx+8}Z','#1C6A61')+path(f'M{xx+8} 258L{xx+66} 202 {xx+114} 263V290H{xx+8}Z','#0D4847')
    s+=circle(xx+61,67,3,'#263D39')+text(xx+20,101,'07:45',24,'#163F3B',700)+text(xx+20,119,'CHINAGI',9,'#335F54',600)+rect(xx+43,281,36,3,t,1)
   s+=line(xx+122,100,xx+122,122,'#202E2B',3)
  s+=dimv(73,50,300,'152 mm')+dimh(94,216,321,'74 mm')+text(155,350,'操作面',16,MUTED,500,'middle')+text(343,350,'背面 / 識別',16,MUTED,500,'middle')
 elif id=='G06':
  # Side elevation and front. 18.5m side at 414 gives 3.9m height 87.
  x=42;y=79
  s+=path(f'M{x} {y+86} V{y+16} Q{x+6} {y+2} {x+29} {y+2}H{x+393}Q{x+411} {y+5} {x+414} {y+26}V{y+86}Z','#E5EADE','#344D5D',2)
  s+=path(f'M{x+1} {y+56}H{x+413}V{y+84}H{x+1}Z',c)+path(f'M{x+1} {y+57}H{x+413}V{y+62}H{x+1}Z',a)
  s+=path(f'M{x+5} {y+15}L{x+27} {y+7}H{x+51}V{y+47}H{x+5}Z','#426075')
  doors=[80,201,326]
  for dx in doors:
   s+=rect(x+dx,y+13,32,66,'#C6D3CB',3,'#39566A',1.4)+rect(x+dx+4,y+18,11,27,'#607884',2)+rect(x+dx+17,y+18,11,27,'#607884',2)
   s+=line(x+dx+16,y+15,x+dx+16,y+78,'#617783',1.3)
  for dx in [55,117,146,175,238,267,296,363,384]:
   s+=rect(x+dx,y+13,24,32,'#557182',3)
  for xx in [79,109,354,384]:
   s+=circle(x+xx,y+88,9,'#3B4644')+circle(x+xx,y+88,4,'#84918D')
  s+=rect(x+150,y+72,74,10,c)+markat(id,x+157,y+69,14,t,t)+text(x+176,y+80,'HAKUJI K1',11,t,700)
  s+=rect(x+130,y-8,103,9,'#A0AEAA',2)+rect(x+230,y-8,31,9,'#A0AEAA',1)
  s+=line(x-14,y+99,x+434,y+99,'#6C7D79',2)
  s+=dimh(x,x+414,y+129,'18.5 m')+text(x+207,y-19,'側面 / 片側3乗降口（案）',15,MUTED,500,'middle')
  # Front same proportional approx 2.80×3.90 scaled 46×64 for communication, not same view scale mark
  s+=path('M195 255 Q195 243 208 241H257Q270 242 270 255V332H195Z',t,'#465D64',2)
  s+=rect(201,247,63,39,'#4B7182',6)+path('M195 293H270V332H195Z',c)+line(195,294,270,294,a,3)
  s+=circle(208,316,4,a)+circle(256,316,4,a)+rect(215,298,34,12,'#2C4B5A',3)+text(232,307,'K1',9,t,700,'middle')
  s+=dimh(195,270,353,'2.80 m')+dimv(184,241,332,'3.90 m')+text(290,288,'前面（拡大）',14,MUTED)
 elif id=='G11':
  # Shaped off-body garment front plus hanger/tag swatch.
  s+=path('M164 53Q178 38 199 38 L228 38 Q239 62 260 62 Q283 61 295 38 H324 Q341 38 354 53 L414 99 379 159 337 133 348 300 Q260 313 171 300 L182 133 140 159 104 100Z','#CBBCB1','#70586C',2)
  s+=path('M228 38 Q238 62 260 62 282 62 295 38 L302 47Q285 75 260 75Q234 75 220 47Z',c)
  s+=line(171,286,349,286,'#B79F95',1.4)+line(172,291,348,291,'#E6D1C2',1,dash='5 3')
  s+=line(182,133,164,61,'#B49B96',1.5)+line(337,133,354,61,'#B49B96',1.5)
  s+=path('M129 110Q148 117 155 134M390 120Q375 117 366 140','none','#AA918E',2)
  s+=rect(294,91,50,45,'#D8C8BC',4,'#9C858A')+markat(id,306,105,12,c,c)
  s+=dimh(181,339,323,'身幅520 mm')+dimv(88,39,302,'着丈680 mm')
  s+=rect(400,216,91,85,c,4)+markat(id,417,229,28,t,t)+text(446,268,'EVERYDAY',12,t,700,'middle',ls=.5)+text(446,288,'織りタグ',12,t,400,'middle')
 elif id=='L01':
  # Front bottle angular shoulder and label. 66x210mm at ratio .31.
  s+=ellipse(244,326,78,11,'#D7E1DA')
  s+=path('M196 63H292V79L309 109Q320 124 320 143V300Q320 318 302 323H187Q168 318 168 300V143Q168 125 179 109L196 79Z','#D6E7DF','#668E94',2)
  s+=path('M175 150L313 150V300Q313 314 299 314H189Q175 313 175 300Z','#C5E6DC')
  s+=rect(191,43,106,26,'#316E7E',6)+path('M197 43H290L296 36H191Z','#508B98')
  for xx in range(200,296,10):s+=line(xx,46,xx,65,'#225766',1)
  s+=rect(175,155,138,99,'#F7F2DB',5)+path('M175 181Q214 164 246 179Q283 196 313 176V197Q282 217 246 201Q208 183 175 202Z',a)
  s+=markat(id,227,167,34,c,a)+text(244,224,'澄 波',24,c,700,'middle')+text(244,243,'500 mL',13,c,600,'middle',ls=.8)
  s+=line(185,272,185,301,'#EAF7EF',4)+dimv(145,36,323,'210 mm')+dimh(168,320,353,'66 mm')+text(375,264,'表示面案',14,MUTED)
  s+=rect(345,83,123,110,'#F0EDD8',4,'#BBC7B9')+text(357,105,'澄波',17,c,700)+text(357,125,'500 mL',15,c,600)
  for yy in (136,145,154,163):s+=line(357,yy,454,yy,'#A6B3A7',1)
  s+=text(357,183,'原料・期限・ロット',10,MUTED)
 elif id=='G13':
  # Isometric furniture, front width 1,100 mm, open structure and shelf, no MICKE copy.
  s+=ellipse(254,315,187,26,'#DEE1D5')
  s+=path('M79 116L312 62 450 122 220 179Z','#D2B787','#866C47',2)+path('M79 116L220 179V193L79 129Z','#9D7A4B')+path('M220 179L450 122V136L220 193Z','#B79260')
  for d in ['M91 135L104 141 104 269 91 263Z','M216 194L230 191 230 327 216 333Z','M427 141L440 137 440 264 427 272Z','M314 78L324 82 324 222 314 224Z']:
   s+=path(d,'#A18257','#745F43',1)
  s+=path('M110 253L223 300 340 270 229 223Z','#C6A476','#866C47',1.2)+path('M110 253L223 300V308L110 262Z','#8F724A')+path('M223 300L340 270V278L223 308Z','#A78A60')
  s+=path('M95 152L217 204 M217 204L428 152','none','#8F7049',2)
  s+=circle(104,147,3,'#DEE2D9')+circle(225,203,3,'#DEE2D9')+circle(433,150,3,'#DEE2D9')
  s+=markat(id,344,148,18,c,c)+line(79,99,79,114,MUTED)+line(311,47,311,61,MUTED)+text(196,61,'1,100 mm',17,MUTED,600,'middle')+line(79,96,311,45,MUTED,1.1)
  s+=line(318,55,451,111,MUTED,1.1)+text(401,73,'620 mm',16,MUTED,'500')
  s+=dimv(62,117,272,'735 mm')+text(322,333,'開放脚・独立棚',16,MUTED,500,'middle')
 elif id=='G29':
  # Parts box with independently dimensioned outside and separate repair wayfinding.
  s+=ellipse(230,306,178,21,'#DEDCD3')
  s+=path('M55 143L270 86 405 144 191 207Z','#D2C8B5','#8F8274',2)+path('M55 143L191 207V254L55 188Z','#D9CFBB','#8F8274',1.6)+path('M191 207L405 144V191L191 254Z','#C3AF91','#8F8274',1.6)
  s+=path('M55 143L270 86 405 144 191 207Z','#E2D2B7')+path('M69 146L270 93 393 144 191 198Z','#BA9B73')
  for xx,yy in [(108,146),(174,128),(241,114),(177,174),(247,156),(310,138)]:
   s+=path(f'M{xx} {yy}L{xx+25} {yy-7} {xx+49} {yy+3} {xx+24} {yy+10}Z','#E9CA95','#D6BA87',1)
  s+=path('M191 207L405 144V190L191 254Z',c)+markat(id,230,195,29,t,t)+text(268,197,'LUEN PARTS',14,t,700,ls=.5)+text(272,221,'01 / PART-ID',11,t)
  s+=dimh(55,405,326,'外形250 × 165 mm')+text(411,177,'高さ45 mm',14,MUTED)+rect(351,35,135,62,'#ECDFCF',5)+markat(id,359,47,30,c,c)+text(397,61,'修理受付',14,c,700)+text(397,79,'部品ID照合',12,MUTED)
 elif id=='G17':
  # Wheelchair side silhouette - candidate proportions, no verified safety or function.
  s+=ellipse(258,303,177,15,'#DDE2D8')+circle(181,220,76,'#3C4643')+circle(181,220,66,'#B2BDB2')+circle(181,220,59,'#F4F2E7')
  for angle in range(0,360,45):
   x=181+59*math.cos(math.radians(angle));y=220+59*math.sin(math.radians(angle));s+=line(181,220,x,y,'#9FACA2',1.8)
  s+=circle(181,220,14,'#64776A',t,1)+circle(181,220,7,c)
  s+=path('M187 127L244 225L320 224 358 283L332 284 294 247H225L181 219Z',c,'#4F6253',2)
  s+=path('M179 136L173 53Q170 43 157 43H146','none','#5D7863',9)+path('M188 135H285L303 157H194Z','#A4B392','#4A6550',2)
  s+=path('M173 64Q185 57 194 70L208 126H181Z','#7D977C','#4D6652',1)
  s+=path('M214 102H279L289 111V132','none','#5C7562',9)+rect(203,97,71,10,'#3C5043',4)+path('M333 246L363 274H395L395 283H359Z','#719177','#4D6455',1.5)
  s+=circle(324,281,20,'#46534C')+circle(324,281,12,'#AEBBAE')+circle(324,281,4,c)+path('M304 233L324 254V263','none','#6A8170',5)
  s+=markat(id,226,137,18,t,t)+dimh(190,284,178,'座奥候補（側面）')+text(257,329,'座幅430 mm／外幅660 mm は正面で今後照合',15,MUTED,500,'middle')
  s+=text(257,354,'荷重・ブレーキ・重心・安全は未試験',14,'#95614A',500,'middle')
 elif id=='G19':
  # Facility modular enclosure front/side (candidate storage function and service door).
  s+=ellipse(260,314,173,14,'#DCDDDF')
  s+=path('M117 64L286 64 347 35 179 35Z','#C9CBD9','#707B91',2)+path('M286 64L347 35V285L286 310Z','#626F87','#394A64',2)
  s+=rect(117,64,169,246,'#DFE1E9',3,'#6A7187',2)+rect(126,74,151,226,'#D0D3DF',3,'#828A9E',1)
  s+=rect(134,81,136,38,c,3)+markat(id,141,89,24,t,t)+text(174,104,'STORE',18,t,700,ls=1)
  for yy in (131,171,211,251):
   s+=rect(135,yy,132,30,'#B4BBD0',4,'#858FA5',1.2)+rect(144,yy+8,70,13,'#8896AC',2)+circle(251,yy+15,3,'#63937C')+line(221,yy+8,221,yy+22,'#68778A',2)
  s+=rect(271,181,6,31,'#454F6D',2)
  # side access seam / vents, no raw electrical circuit.
  for yy in (100,111,122,133,144):s+=path(f'M302 {yy}l30 -15','none','#ABB3CA',1.2)
  s+=dimh(117,286,336,'700 mm')+dimv(100,64,310,'2,000 mm')+text(354,59,'850 mm',15,MUTED,500)
  s+=text(385,178,'筐体＋保守扉',14,MUTED,500)+text(385,202,'容量・熱・安全',14,MUTED)+text(385,220,'は未設定',14,'#95614A')
 elif id=='L11':
  # Sign front: accessible information layout; bilingual text is proposed presentation only.
  s+=rect(54,48,420,248,'#E3E5D5',9,'#85917B',2)+rect(66,60,396,224,'#F1EFE1',7)+rect(66,60,396,82,c,7)
  s+=markat(id,86,74,50,t,a)+text(153,102,'葉灯診療所',30,t,700)+text(155,128,'HATOBI CLINIC',14,t,500,ls=1.6)
  s+=text(88,177,'受付',29,c,700)+text(88,201,'Reception',17,MUTED,500)
  s+=path('M400 176L429 195 400 214V202H368V188H400Z',c)
  s+=line(88,215,440,215,'#B6BEAE',1.4)+text(88,246,'予約・言語案内',20,c,700)+text(88,266,'Appointments / Language',14,MUTED)
  s+=dimh(54,474,327,'600 mm')+dimv(34,48,296,'350 mm')+text(265,353,'案内情報は施設状態と連動予定',15,MUTED,500,'middle')
 return group(s)
# A separate 3-column sheet each group for zoomable labels and product diagrams.
for page in range(3):
 ww,hh=1860,835
 body=rect(0,0,ww,hh,BG)+header(f'商品・施設への展開 / {page+1:02}', '模式図・各図独立 / 寸法は候補値',ww)
 for j,id in enumerate(IDS[page*3:page*3+3]):
  p=LV[id]; b=B[id]; c,a,t=p['palette'];x=50+j*590;y=155
  z=rect(0,0,580,620,WHITE,10,HAIR)+text(22,39,id+' / '+p['cat'],16,MUTED,700,ls=1)+text(22,69,p['refdisplay'],18,'#53685B')+text(22,99,'→ '+p['product'],23,INK,700)
  z+=rect(22,118,536,382,'#F1F0E9',7)
  z+=group(product(id),'translate(22 118)')
  z+=text(22,535,p['dim'],18,INK,700)+text(22,566,p['parts'],17,MUTED)+lockup(id,22,580,32)
  z+=text(557,606,'比較候補',15,MUTED,400,'end') 
  body+=group(z,f'translate({x} {y})')
 body+=footer(ww,hh); svgfile(f'product-board-{page+1:02}.svg',ww,hh,body,f'WORLD104 design applications {page+1}');exp(f'product-board-{page+1:02}.svg')
# Compact contact board combining scaled panels for quick comparisons; read detailed views separately.
w,h=1520,1750; body=rect(0,0,w,h,BG)+header('製品・施設コンセプト一覧','模式図 / 詳細は製品比較図01–03',w)
for n,id in enumerate(IDS):
 p=LV[id];x=40+n%3*483;y=150+n//3*510
 z=rect(0,0,473,495,WHITE,10,HAIR)+text(16,31,id+' / '+p['cat'],16,MUTED,700)+text(16,62,p['refdisplay'],18,MUTED)+text(16,93,'→ '+p['product'],20,INK,700)
 z+=rect(16,109,441,320,'#F1F0E9',5)+group(product(id),'translate(18 112) scale(.82)')+text(16,456,p['dim'],15,INK,600)+text(16,480,'独自案｜実物未検証',15,MUTED)
 body+=group(z,f'translate({x} {y})')
body+=footer(w,h);svgfile('product-contact.svg',w,h,body,'WORLD104 product and service contact sheet');exp('product-contact.svg')
# Machine records: design IDs distinct from existing brand IDs; future entities not yet created.
records=[]
for id in IDS:
 b=B[id];r=R[id];p=LV[id]
 records.append({
 'design_id':f'W104-BV-{id}-R01','brand_id':id,'country_id':b['country_id'],'brand_ja':b['brand_ja'],'brand_en':b['brand_en'],'organization_candidate':b['org_ja'],
 'reference':{'scope_id':r['scope_id'],'source_id':r['source_id'],'referent_name':r['referent_name'],'source_url':r['source_url'],'access_evidence':r['access_evidence'],'reference_kind':r['origin'],'rights':r['rights'],'function_fields':r['design_fields'],'remaining_gap':r['remaining_gap']},
 'identity':{'symbol_design':p['mark'],'palette_roles':{'principal':p['palette'][0],'accent':p['palette'][1],'neutral':p['palette'][2]},'wordmark_font_proposal':'Noto Sans CJK JP; exact W78 brand candidate name; SVG text editable; font rights review before runtime packaging','symbol_svg':id+'-symbol.svg','mono_svg':id+'-mono.svg','lockup_svg':id+'-identity.svg','clear_space_symbol_width_ratio_candidate':0.16,'minimum_mark_px_candidate':16,'minimum_lockup_px_candidate':100},
 'application':{'existing_product_seed':b['product_example'],'proposed_visual_product':p['product'],'dimension_label':p['dim'],'dimension_values_candidate_mm':p['scale'],'parts_or_service':p['parts'],'dimensions_source':'illustrative design proposal, not sourced from real reference; any existing W78 quantity identified separately','same_scale_across_objects':False,'orthographic_measurement_verified':False},
 'status':{'brand_design_approved':False,'product_artifact_verified':False,'functional_validation':False,'trademark_clearance':False,'designer_liv_id':None,'operator_organization_runtime_id':None,'production_object_id':None,'concept_only':True}
 })
(OUT/'brand-visual-candidates.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
# Extend the existing 224 queue without generating or implicitly approving any logo.
linked={r['org_id']:r for r in LINKS}
q=[]
for b in ORIG:
 id=b['id']; l=linked[id]
 q.append({'brand_id':id,'country_id':b['country_id'],'sector':b['sector'],'reference_scope':l['reference_granularity'],'source_ref_ids':l['source_ids'],'product_seed':b['product_example'],'design_candidate_id':f'W104-BV-{id}-R01' if id in IDS else None,'visual_state':'2D identity/application candidate' if id in IDS else 'reference only; visual proposal not created','brand_design_approved':False,'runtime_object_created':False})
(OUT/'brand-visual-queue-224.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')
# Structural validation; PNG pixel testing separate script.
svgs=sorted(OUT.glob('*.svg')); errs=[]
for file in svgs:
 try:root=ET.parse(file).getroot()
 except Exception as e:errs.append((file.name,str(e)));continue
 if root.tag!='{http://www.w3.org/2000/svg}svg':errs.append((file.name,'not SVG'))
 if not root.get('viewBox'):errs.append((file.name,'no viewBox'))
 for e in root.iter():
  tag=e.tag.split('}')[-1]
  if tag in ('image','script','foreignObject','use'):errs.append((file.name,'non-original/external content risk '+tag))
  if any(k.endswith('href') for k in e.attrib):errs.append((file.name,'href not allowed'))
assert not errs, errs
assert len(q)==224 and len(set(x['brand_id'] for x in q))==224
assert len(records)==9 and all(not x['status']['brand_design_approved'] for x in records)
assert Counter(x['reference_scope'] for x in q)=={'individual_candidate':52,'shared_sector':172}
print('SVG files',len(svgs),'queue',len(q),'candidates',len(records))
