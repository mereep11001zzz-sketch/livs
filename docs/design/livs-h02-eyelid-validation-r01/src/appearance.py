"""Matched-area colour diagnostic of raw Cycles exposures against concept B. No image adjustment."""
from atlas import *

SPEC=json.loads((ROOT/'inputs/registration.json').read_text())
def spots(p):
    pos=SPEC[p]
    yield 'field',*pos['origin'],60,30
    for s in ('R','L'):
        for key in ('browHead','browPeak','pupil'):
            yield s+'.'+key,*pos[s][key],2.5,2.5
        for tag,key,v in [('trough','pupil',14),('cheek','pupil',22),('orbit','inner',-12)]:
            x,y=pos[s][key]
            yield s+'.'+tag,x,y+v,2.5,2.5
    yield 'radix',*pos['origin'],2.5,2.5

def average(image,offset,w):
    # Pixel centres in the illustration and exact corresponding area weights in the exposure.
    l=(offset-.5)*w+image*.5
    r=l+w
    begin,end=int(np.min(l)),int(np.ceil(np.max(r)))
    assert begin>=0 and end<=image
    t=np.arange(begin,end)
    weights=np.maximum(0,np.minimum(t[None,:]+1,r[:,None])-np.maximum(t[None,:],l[:,None]))/w
    assert np.allclose(weights.sum(axis=1),1)
    return slice(begin,end),weights

def measure(p,stage,fn):
    a=rgb(ROOT/SPEC['path'])
    b=rgb(fn)
    h,w=b.shape[:2]
    assert (w,h)==(840,400)
    factor=w/128/SPEC['scale']
    ox,oy=SPEC[p]['origin']
    for tag,x,y,sx,sy in spots(p):
        # Half-open rectangles. Nearest five centres, ties toward the smaller coordinate.
        ix=np.arange(math.ceil(x-sx-.5),math.ceil(x+sx-.5))
        iy=np.arange(math.ceil(y-sy-.5),math.ceil(y+sy-.5))
        raw=a[np.ix_(iy,ix)]
        col,u=average(w,ix+.5-ox,factor)
        row,v=average(h,iy+.5-oy,factor)
        observed=np.stack([v@ch@u.T for ch in b[row,col].transpose(2,0,1)],axis=-1)
        assert raw.shape==observed.shape and len(ix)*len(iy)==4*sx*sy
        err=np.abs(raw-observed)
        val=dict(subject=p,stage=stage,tag=tag,first_col=ix[0],first_row=iy[0],width=len(ix),height=len(iy))
        for k,z in [('ref',raw),('render',observed)]:
            for ch,c in zip('rgb',z.mean(axis=(0,1))):
                val[k+'_'+ch]=round(float(c),4)
        val.update(mae=round(float(err.mean()),5),p95=round(float(np.percentile(err.mean(axis=-1),95)),5))
        yield val

def compare(media,data,mode):
    dest=data/'tone'
    dest.mkdir(exist_ok=True,parents=True)
    observations=[]
    for p in SUBJECTS:
        for stage in ['edge'] if mode=='before' else ['edge','tone']:
            observations.extend(measure(p,stage,media/stage/f'{p}-{stage}-front.png'))
        rows=[r for r in observations if r['subject']==p]
        for r in rows:
            print(p,r['stage'],r['tag'],r['mae'],[round(r['ref_'+i]) for i in 'rgb'],[round(r['render_'+i]) for i in 'rgb'])
        if mode=='before':
            continue
        panels=[]
        for pose,side in [('front','正面'),('detail','本人左眼'),('oblique','斜め')]:
            for key,title in [('edge','元の材質'),('tone','局所の材質を調整')]:
                text=title+'　'+side
                if pose=='front':
                    entire=next(r for r in rows if r['tag']=='field' and r['stage']==key)
                    text+=f"　平均色差 {entire['mae']:.2f} / 255"
                panels.append((text,media/key/f'{p}-{key}-{pose}.png'))
        grid(media,p+'-tone.png','20   /   LIGHT',p+'　同じ輪郭に落ちる光',
             '新しい形は加えず、眉の土台の透け、眼窩に沿う肌、瞳の色と反射を調整。同じ撮影と種で左右の差を見る。',
             '正面の数値は原画の瞳中点を中心とする120 × 60画素の平均RGB絶対差。小さいほど近い。色差と人物の同一性は別に検討。',panels,w=800,h=381)
    if mode!='before':
        write(dest/'appearance.csv',observations)
        onset(media/'tone',media/'tone',data/'tone')

if __name__=='__main__':
    compare(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3] if len(sys.argv)>3 else 'after')
