import numpy as np,csv,json,colorsys
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
p=Path(__file__).resolve().parent;b=p.parent
z=np.load(b/'livs-history-society-r05/geo-source/territory.npz');a=z['territorial_index_candidate'];land=z['physical_land_candidate'];H,W=a.shape
g=list(csv.DictReader(open(p/'anchor-177.tsv'),delimiter='\t'));known=np.isin(a,[int(x['current_grid']) for x in g]);q=np.load(p/'candidate-snapshots.npz');stats={(int(x['year']),x['profile']):x for x in csv.DictReader(open(p/'snapshot-summary.tsv'),delimiter='\t')}
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';bold='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def text(d,x,y,s,n=25,c='#1c3143',heavy=False):d.text((x,y),s,font=ImageFont.truetype(bold if heavy else font,n,index=0),fill=c)
def panel(d,x,y,w,h):d.rounded_rectangle((x,y,x+w,y+h),radius=16,fill='white')
sea=[195,218,236];unreached=[217,220,215];single=[44,146,126];multi=[235,167,71];protected=[162,173,184]
def hist(y):
 count=q[f'y{y}_count'];rgb=np.zeros((H,W,3),np.uint8);rgb[:]=sea;rgb[land]=protected;rgb[known]=unreached;rgb[count==1]=single;rgb[count>1]=multi
 return Image.fromarray(rgb)
def modern():
 rgb=np.zeros((H,W,3),np.uint8);rgb[:]=sea;rgb[land]=protected
 palette=np.zeros((65536,3),np.uint8)
 for x in g:
  k=int(x['current_grid']);c=colorsys.hsv_to_rgb((k*.61803398875)%1,.44,.82);palette[k]=tuple(int(255*v) for v in c)
 rgb[known]=palette[a[known]]
 return Image.fromarray(rgb)
im=Image.new('RGB',(1560,1360),'#f3f6fa');d=ImageDraw.Draw(im)
text(d,48,23,'LIVS 歴史地理の候補図　1400〜2301年',43,heavy=True)
text(d,48,81,'現在の物理地理を参照した陸上到達圏の比較。過去の国境の確定図ではない。',26,'#52677b')
for n,y in enumerate([1400,1600,1800,2000,2200,2301]):
 x=43+(n%2)*750; yy=132+(n//2)*385;panel(d,x,yy,725,370)
 if y==2301:
  text(d,x+18,yy+10,'2301年：固定W108候補地図',30,heavy=True);img=modern()
  note='現存177国の候補領域をそのまま表示'
 else:
  s=stats[y,'R100'];text(d,x+18,yy+10,f'環暦 {y}年：{s["active_anchors"]} 起点',30,heavy=True)
  img=hist(y);note=f'単独 {int(s["single_cells"]):,} / 重複 {int(s["multiple_cells"]):,} セル'
 img=img.resize((690,286),Image.Resampling.NEAREST)
 # Preserve aspect of equal-area grid (map squashed if use wrong resize); use half height instead.
 img=img.resize((690,274),Image.Resampling.NEAREST) if False else img
 # actual 2:1 ratio
 img=(modern() if y==2301 else hist(y)).resize((660,330),Image.Resampling.NEAREST)
 # 330 tall leaves no note; reduce to 600x300 and center
 img=img.resize((610,305),Image.Resampling.NEAREST)
 im.paste(img,(x+55,yy+48));text(d,x+18,yy+350,note,19,'#52677b')
text(d,48,1292,'■ 単独到達圏',24,'#2c927e');text(d,275,1292,'■ 複数到達圏',24,'#cc8528');text(d,520,1292,'■ 未到達（不明）',24,'#798477');text(d,819,1292,'■ 現代国ID外・保護',24,'#728497');text(d,1195,1292,'※青：水域',24,'#6686a4')
text(d,48,1325,'現代の地図は上書きしない。陸上だけの候補範囲で、航路・山地・歴史上の管轄は未確定。',21,'#52677b')
im.save(p/'LIVS-history-world-snapshots.png')
# Island case map.
z2=np.load(p/'P011-P012-geometry-variants.npz');ids=z2['cell_ids'];r1=z2['reach_a_km'];r2=z2['reach_b_km'];current=z2['current_W108'];yr,xr=np.divmod(ids,W);y0,y1=yr.min()-4,yr.max()+5;x0,x1=xr.min()-4,xr.max()+5
base=a[y0:y1,x0:x1];LL=land[y0:y1,x0:x1]
res={x['variant']:x for x in csv.DictReader(open(p/'island-alternative-geometry.tsv'),delimiter='\t')}
im=Image.new('RGB',(1560,1020),'#f3f6fa');d=ImageDraw.Draw(im);text(d,48,22,'ラヴェリエ／コスタリノ　歴史境界の比較案',43,heavy=True);text(d,48,80,'同じ実地理の島836セルを使用。現在の国境線を過去の線として複製しない。',26,'#52677b')
cols={41:(35,142,126),42:(197,125,75),0:(234,199,100)}
for j,margin in enumerate([0,5,15,None]):
 x=45+j*380;y=142;panel(d,x,y,351,460)
 if margin is None:v=current;label='現在W108';sub='312 / 524セル';note='固定の現代候補'
 else:
  v=np.where(r1+margin<r2,41,np.where(r2+margin<r1,42,0));r=res[f'M{margin}'];label=f'境界案 M{margin}';sub=f'{r["old_A"]} / {r["old_B"]} / {r["old_unresolved"]}';note=f'未決帯 {margin}kmの距離差'
 text(d,x+16,y+13,label,29,heavy=True);text(d,x+16,y+57,note,21,'#52677b')
 rgb=np.zeros(base.shape+(3,),np.uint8);rgb[:]=sea;rgb[LL]=unreached
 for color in [0,41,42]:
  m=v==color;rgb[yr[m]-y0,xr[m]-x0]=cols[color]
 img=Image.fromarray(rgb);s=min(315/img.width,290/img.height);img=img.resize((int(img.width*s),int(img.height*s)),Image.Resampling.NEAREST);im.paste(img,(x+18,y+120))
 text(d,x+16,y+391,sub,24,heavy=True)
 if margin is not None:text(d,x+16,y+425,'正式領域ではない',21,'#52677b')
panel(d,45,626,1470,280);text(d,73,647,'M5案を選んだ場合の現代候補への差分（全836セル）',31,heavy=True)
text(d,75,708,'782セル：同じラベル',30,'#08776a',True);text(d,595,708,'14セル：異なるラベル',30,'#a46130',True);text(d,1100,708,'40セル：未決',28,'#a47a21',True)
text(d,75,773,'2290年に境界資料の共同照会を提案。実際の領有権移転・批准・発効は未確定。',26)
text(d,75,829,'■ ラヴェリエ',24,'#238e7e');text(d,435,829,'■ コスタリノ',24,'#c57d4b');text(d,805,829,'■ 判断保留帯',24,'#bb8b20')
text(d,50,942,'年も位置も創作可能性の比較。両者の正式な合意なしに国籍・土地・家族の履歴は書き換えない。',23,'#52677b')
im.save(p/'LIVS-island-boundary-variants.png')
