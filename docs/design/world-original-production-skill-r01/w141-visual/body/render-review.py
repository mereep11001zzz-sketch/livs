import numpy as np, hashlib, json, sys, argparse
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent
WORK=ROOT.parent.parent
src=WORK/'w132-body/source'
views=[('正面',(0,-1,0),(-.55,-.8,.7)),('背面',(0,1,0),(-.55,.8,.7)),('右側',(1,0,0),(.8,-.55,.7)),('前上斜め',(1,-1,.55),(.85,-.3,.55)),('下方斜め',(1,-1,-.45),(-.3,-.95,.15))]
W,H=360,400; scale=850.; origin=np.array([0.,0.,.99])
BG=np.array([26.,46.,61.]); COLOR=np.array([208.,208.,205.])
fonts='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
font=ImageFont.truetype(fonts,20); fsmall=ImageFont.truetype(fonts,16)
def unit(v): return np.asarray(v)/np.linalg.norm(v)
def render(v,f,camera,light):
    eye=unit(camera); right=unit(np.cross([0.,0.,1.],eye)); up=np.cross(eye,right)
    q=v-origin
    p=np.stack([W/2+q@right*scale,H/2-q@up*scale,q@eye],axis=1)
    fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    n=np.zeros_like(v)
    for i in range(3): np.add.at(n,f[:,i],fn)
    n /= np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-15)
    s=.36+.64*np.clip(n@unit(light),0.,1.)
    zz=np.full((H,W),-1e9); out=np.broadcast_to(BG,(H,W,3)).copy()
    a=p[f]; low=np.floor(a[:,:,:2].min(axis=1)).astype(int); high=np.ceil(a[:,:,:2].max(axis=1)).astype(int)
    inds=np.flatnonzero((high[:,0]>=0)&(low[:,0]<W)&(high[:,1]>=0)&(low[:,1]<H))
    for i in inds:
        t=a[i]; x0,y0=np.maximum(low[i],0); x1,y1=np.minimum(high[i],(W-1,H-1))
        yy,xx=np.mgrid[y0:y1+1,x0:x1+1]; xx=xx+.5; yy=yy+.5
        x,y=t[:,:2].T
        d=(y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2])
        if abs(d)<1e-10:continue
        w0=((y[1]-y[2])*(xx-x[2])+(x[2]-x[1])*(yy-y[2]))/d
        w1=((y[2]-y[0])*(xx-x[2])+(x[0]-x[2])*(yy-y[2]))/d
        w2=1-w0-w1
        z=w0*t[0,2]+w1*t[1,2]+w2*t[2,2]
        sub=zz[y0:y1+1,x0:x1+1]; mask=(w0>=-1e-9)&(w1>=-1e-9)&(w2>=-1e-9)&(z>sub)
        if np.any(mask):
            sub[mask]=z[mask]
            shade=w0*s[f[i,0]]+w1*s[f[i,1]]+w2*s[f[i,2]]
            out[y0:y1+1,x0:x1+1][mask]=(shade[...,None]*COLOR)[mask]
    return Image.fromarray(np.uint8(np.clip(out,0,255)))
def load(path,base=None):
    m=np.load(path); 
    if 'outer_v' in m: return m['outer_v'],m['outer_f']
    if 'exterior_v' in m: return m['exterior_v'],m['exterior_f']
    p=np.load(base); v=p['exterior_v'].copy(); v[m['exterior_changed_indices']]=m['exterior_changed_v']; return v,p['exterior_f']
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def board(label,path,base=None):
    v,f=load(path,base); b=Image.new('RGB',(W*len(views),H+74),'#122536'); d=ImageDraw.Draw(b)
    d.text((12,5),label+'  |  同一正投影・原点・光源（独立ソフトウェア描画）',font=font,fill='white')
    for j,(name,c,l) in enumerate(views):
        im=render(v,f,c,l); b.paste(im,(j*W,37)); d.text((j*W+12,H+43),name,font=fsmall,fill='white')
    b.save(ROOT/f'{label}.png')
    return {'label':label,'source_sha256':sha(path),'base_sha256':sha(base) if base else None,'render_sha256':sha(ROOT/f'{label}.png'),'mesh_vertices':len(v),'mesh_triangles':len(f)}
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--baseline',action='store_true');ap.add_argument('--third');ap.add_argument('--candidate',nargs='*'); args=ap.parse_args()
    rows=[]
    if args.baseline:
        for name,label in [('direct','K-old'),('field-local','M-old')]:
            rows.append(board(label,src/f'stage1__{name}__geometry.npz'))
    if args.candidate:
        p=sorted(map(Path,args.candidate),key=sha)
        for i,path in enumerate(p):
            rows.append(board(f'X{i+1}',path,src/'stage1__field-local__geometry.npz'))
    if args.third: rows.append(board('X3',Path(args.third),src/'stage1__field-local__geometry.npz'))
    (ROOT/('third-map.json' if args.third else 'baseline-map.json' if args.baseline else 'candidate-map.json')).write_text(json.dumps({'views':views,'center':origin.tolist(),'scale_px_per_m':scale,'size':[W,H],'shading':'vertex averaged geometric normals, interpolated scalar diffuse; exact sample z-buffer; no artistic texture','mapping':rows},ensure_ascii=False,indent=2)+'\n')
