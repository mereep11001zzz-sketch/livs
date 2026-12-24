"""Area-weighted colour report, including every fixed neighbourhood that moved away from B."""
from appearance import *
def draw(media,data):
    rows=table(data/'tone/appearance.csv')
    caption={'field':'中央全域','browHead':'眉頭','browPeak':'眉山','pupil':'瞳中央',
             'trough':'瞳の下14 px','cheek':'瞳の下22 px','orbit':'目頭の上12 px','radix':'鼻根'}
    im,d=page(1656,1536,'21   /   B   +   RGB','原画のどこに近づき、どこで離れたか',
        '上は原画Bの切り出し。色枠は原画5 × 5画素の測定窓。調整後に平均絶対差が減った窓を緑、増えた窓を赤で表示。')
    original=Image.open(ROOT/SPEC['path']).convert('RGB')
    for j,p in enumerate(SUBJECTS):
        x=40+j*808
        ox,oy=SPEC[p]['origin']
        u,v=round(ox-80),round(oy-38)
        ref=original.crop((u,v,u+160,v+76))
        obs=[r for r in rows if r['subject']==p and r['stage']=='edge']
        upd=[r for r in rows if r['subject']==p and r['stage']=='tone']
        change=sum(float(a['mae'])>float(b['mae']) for a,b in zip(obs[1:],upd[1:]))
        label(d,x+1,187,p+'　/　本人右は画面左',23,INK,'b')
        label(d,x+760,188,f'差が減った局所　{change} / 13',22,TEAL,'b','rt')
        at(im,ref,x+4,231,752,357,True)
        for k,t in [(0,'位置'),(238,'原画'),(318,'変更前'),(404,'変更後'),(540,'差・前'),(705,'差・後')]:
            label(d,x+k,626,t,19,MUTED,'r','lt' if k<500 else 'mt')
        for i,(a,b) in enumerate(zip(obs,upd)):
            assert a['tag']==b['tag']
            parts=a['tag'].split('.')
            side=({'L':'左','R':'右'}[parts[0]]+'　') if len(parts)>1 else ''
            col=TEAL if float(a['mae'])>float(b['mae']) else BRICK
            if i:
                x1=x+4+(int(a['first_col'])-u)*752/160
                y1=231+(int(a['first_row'])-v)*357/76
                d.rectangle((x1-1,y1-1,x1+24,y1+24),outline=PURE,width=5)
                d.rectangle((x1-1,y1-1,x1+24,y1+24),outline=col,width=3)
            y=680+i*56
            d.line((x,y-12,x+760,y-12),fill=LINE,width=2 if i==1 else 1)
            label(d,x,y+4,side+caption[parts[-1]],21,INK,'b' if not i else 'r')
            for offset,info,field in [(238,a,'ref'),(318,a,'render'),(404,b,'render')]:
                d.rectangle((x+offset,y,x+offset+56,y+30),fill=tuple(round(float(info[field+'_'+k])) for k in 'rgb'))
            label(d,x+542,y+4,f"{float(a['mae']):.2f}",22,MUTED,'m','mt')
            label(d,x+621,y+3,'→',21,MUTED,'r','mt')
            label(d,x+705,y+4,f"{float(b['mae']):.2f}",22,col,'m','mt')
    footer(im,d,'色見本は窓の平均RGB。差は画素ごとに計算してから平均した8 bit値。中央全域は120 × 60画素で、局所の平均ではない。')
    im.save(media/'tone-regions.png')

if __name__=='__main__':
    draw(*map(Path,sys.argv[1:]))
