import json, pathlib
from PIL import Image, ImageDraw, ImageFont
P=pathlib.Path(__file__).parent
D=json.loads((P/'fixtures.json').read_text())
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
def f(n): return ImageFont.truetype(font,n)
palette={'wood':'#C8A979','steel':'#7F94AA','polymer':'#83B9B2','foam':'#D8DED8','glass':'#CBE7F5','rubber':'#595B63','concrete':'#B3B6BA'}
def lines(draw, x,y,s,size=22,fill='#19303E'):
    draw.text((x,y),s,font=f(size),fill=fill)
def view(draw, fixture, ox,oy,w,h,axis,lab):
    dims=fixture['dimensions_m']
    u,v=axis
    scale=min((w-60)/dims[u],(h-80)/dims[v])
    left=ox+(w-dims[u]*scale)/2;bottom=oy+40+(h-80+dims[v]*scale)/2
    # painters order from rear to front
    depth=3-u-v
    for part in sorted(fixture['parts'],key=lambda p:p['origin'][depth],reverse=(v!=1)):
        p=part['origin'];s=part['size']
        x=left+p[u]*scale;y=bottom-(p[v]+s[v])*scale
        rect=(x,y,x+s[u]*scale,y+s[v]*scale)
        if not all(a>=0 for a in rect):continue
        if fixture['id']=='FX13' and u==0 and v==1:
            draw.ellipse(rect,fill=palette[part['material']],outline='#233344',width=2)
        else:draw.rectangle(rect,fill=palette[part['material']],outline='#233344',width=2)
    lines(draw,ox+8,oy,lab,17)
    lines(draw,ox+8,oy+h-28,f'{dims[u]*1000:g} × {dims[v]*1000:g} mm',18)
for index in range(3):
    items=D['fixtures'][index*5:index*5+5]
    im=Image.new('RGB',(1600,2080),'#F4F6F8');dr=ImageDraw.Draw(im)
    lines(dr,45,30,f'WORLD131｜実寸設計フィクスチャ {index+1}/3',43)
    lines(dr,48,98,'形状・寸法・部品接続の設計候補 ／ 本番モデル・安全認証ではない',25)
    for row,fixture in enumerate(items):
        y=160+row*364;dr.rounded_rectangle((35,y,1565,y+346),radius=18,fill='white',outline='#CED9DE',width=2)
        lines(dr,56,y+13,fixture['id']+' '+fixture['label'],27)
        places=fixture['places'];
        for k in range(0,len(places),4):lines(dr,56,y+51+(k//4)*18,' / '.join(places[k:k+4]),15)
        lines(dr,56,y+90,'用途：'+fixture['interaction'],19)
        lines(dr,56,y+125,f"前方余裕 {fixture['front_clearance_m']*1000:g}mm",19)
        lines(dr,56,y+154,f"部品 {len(fixture['parts'])}個 / 名目質量 {fixture['nominal_mass_kg']:.2f}kg",18)
        c=fixture['capacity'];desc=[]
        names={'persons_through':'同時通過','clear_width_m':'有効幅(m)','clear_height_m':'有効高(m)','seat_count':'座数','mass_limit_kg':'荷重候補kg','seat_height_m':'座面高m','top_load_kg':'卓上荷重kg','slot_count':'収納段数','slot_inner_m':'棚内寸m','slot_load_kg':'棚段荷重kg','simultaneous_transactions':'処理枠','nominal_liquid_ml':'液体容量mL','nominal_l_per_min':'流量候補L/min','basin_l':'受水容量L','basin_inner_m':'受水槽内寸m','inner_m':'内寸m','payload_kg':'積載候補kg'}
        for k,v in c.items():desc.append(f'{names[k]}：{v}')
        for j,t in enumerate(desc):lines(dr,56,y+192+j*27,t,17)
        view(dr,fixture,500,y+10,330,310,(0,2),'正面 X–Z')
        view(dr,fixture,845,y+10,330,310,(1,2),'側面 Y–Z')
        view(dr,fixture,1190,y+10,330,310,(0,1),'平面 X–Y')
    x=45
    for k,v in palette.items():
        dr.rectangle((x,2008,x+24,2032),fill=v,outline='#253344');lines(dr,x+32,2005,D['materials'][k]['label'],17);x+=210
    lines(dr,45,2046,'各図は個別縮尺。構成部品の名目体積から質量を推定。耐力・運動・素材実測は未検証。',18)
    im.save(P/f'fixture-board-{index+1}.png',optimize=True)
