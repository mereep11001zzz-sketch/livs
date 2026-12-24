"""Evidence figure for the graders. Positions come from records, not a new visual read."""
from PIL import Image,ImageDraw
from plates import BASE,PAPER,NAVY,DARK,GREEN,TEAL,LIGHT,ORANGE,OFFWHITE,MUTED,put,heading
from prepare_g1 import rows,KING,picture

def report():
    a,b=(rows(KING/f'F01-{r}.csv')for r in ('r03','r04'))
    def mark(data,k):
        return next(r for r in data if r['feature']==k+'_screen_right')
    points=[[mark(p,'ear_lobe'),mark(p,'ear_rim_outer')] for p in (a,b)]
    im,d=heading(1512,1060,'F01    Reading the screen-right ear','G1     /     GRADING KEY ONLY')
    put(d,46,146,'Both renders use the same registered camera. Coordinates and error bands use the artwork crop in pixels.',21,MUTED)
    x0,y0=202,125
    width,height=88,120
    mag=4
    for i,tag in enumerate(['Artwork','R03','R04']):
        x=46+384*i
        y=245
        put(d,x,207,tag,22,GREEN,True)
        raw=picture(KING/('F01-original.png' if not i else f'F01-r0{i+2}-art_head.png'))
        src=(x0,y0,x0+width,y0+height)
        if i:
            src=tuple((p-o)/.4+500 for p,o in zip(src,(174.5,161,174.5,161)))
        im.paste(raw.resize((mag*width,mag*height),Image.Resampling.LANCZOS,box=src),(x,y))
        for j,point in enumerate(points[max(0,i-1)]):
            k,l=('render_u','render_v') if i else ('source_x','source_y')
            px,py=x+mag*(float(point[k])-x0),y+mag*(float(point[l])-y0)
            color=GREEN if j==0 else ORANGE
            for size,c in ((4,OFFWHITE),(2,color)):
                if j==0:
                    d.ellipse((px-9,py-9,px+9,py+9),outline=c,width=size)
                else:
                    d.line([(px,py-11),(px+11,py),(px,py+11),(px-11,py),(px,py-11)],fill=c,width=size)
            sign=-1 if j else 1
            end=py+sign*29
            d.line((px+9,py,x+304,end),fill=color,width=3)
            d.rounded_rectangle((x+293,end-14,x+330,end+14),radius=8,fill=color)
            put(d,x+311,end,'H' if j else 'L',17,OFFWHITE,True,'mm')
    x=1204
    put(d,x,246,'L    Lobe',23,GREEN,True)
    put(d,x,295,'Visible landmark',20,NAVY)
    put(d,x,332,'Band   ±9 px per axis',18,MUTED)
    put(d,x,410,'H    Outer rim',23,ORANGE,True)
    put(d,x,459,'Uncertain match',20,NAVY)
    put(d,x,496,'Band   ±10 px per axis',18,MUTED)
    put(d,x,595,'Hair obscures the',19,MUTED)
    put(d,x,625,'true outer boundary',19,MUTED)
    put(d,x,655,'in the artwork.',19,MUTED)
    d.rectangle((0,765,1512,1060),fill=DARK)
    put(d,45,797,'SIGNED DIFFERENCE     /     RENDER MINUS ARTWORK',17,TEAL,True)
    for x0,title in [(46,'Landmark'),(430,'R03    (dx, dy)'),(738,'R04    (dx, dy)'),(1040,'Interpretation')]:
        put(d,x0,853,title,20,LIGHT,True)
    for i,name in enumerate(['L    Lobe','H    Outer rim']):
        y=918+i*57
        put(d,46,y,name,23,OFFWHITE,True)
        for j,xx in enumerate((430,738)):
            p=points[j][i]
            put(d,xx,y,f"({float(p['du']):+.1f}, {float(p['dv']):+.1f})",22,OFFWHITE)
        put(d,1040,y,['New horizontal miss','Check correspondence first'][i],22,OFFWHITE)
    im.save(BASE/'judge/g1/ear-key.png',optimize=True)
if __name__=='__main__':
    report()
