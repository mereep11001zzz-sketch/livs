"""Test an alternate closing action without altering the open shape or moving an eyelid edge."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from attachments import *
from groom import assert_same
from motion import TIME

def unwrap(G,eye,b,i=9,interval=False):
    # A short meridian of the return. At closure only, match its adjacent slopes.
    # Endpoints and every point of the two free margins are held exactly.
    P=G.astype(float)
    j=29
    W=eye['w']
    span=W[j]-W[i]
    assert span.min()>0
    gain=smooth(.035,.345,b) if interval else smooth(.55,1,b)
    weight=(gain*smooth(.92,.62,abs(eye['a']))*eye['upper'])[None,:,None]
    a,c=P[i],P[j]
    u=np.arange(1,j-i)[:,None]/(j-i)
    u=.55*u+.45*(1-(1-u)**3)
    new=lerp(a,c,u[...,None])
    v0=(a[:,1]-P[i-1,:,1])/(W[i]-W[i-1])
    v1=(P[j+1,:,1]-c[:,1])/(W[j+1]-W[j])
    new[...,1]=lerp(a[:,1],c[:,1],u*u*(3-2*u))+u*(1-u)*span*((1-u)*v0-u*v1)
    P[i+1:j]=lerp(P[i+1:j],new,weight)
    return P.astype('f')

def relaxed(G,e,b):
    if b>=1.:
        return unwrap(G,e,b)
    short=unwrap(G,e,b,i=6,interval=True)
    if b<.50:
        return short
    return lerp(short,unwrap(G,e,b,i=9,interval=True),smooth(.5,1,b)).astype('f')

def augment(p,blink,glide=False):
    original,idx,eyes=pair(p,'mono',blink=blink)
    updated=original.copy()
    changes={}
    for ring,(side,e) in zip(idx,eyes.items()):
        patch=(relaxed if glide else unwrap)(original[ring],e,blink)
        updated[ring]=patch
        for k,(v,f) in layers(e,patch,anterior=True).items():
            if k in ('UpperPlate','Lift'):
                changes[k+'.'+side]=v
    return {'H02.Surface':updated,**changes}

def write(src,out,check=False,glide=False):
    out.mkdir(exist_ok=True,parents=True)
    for p in SUBJECTS:
        filename=p+'-mono.blend'
        sc=load_source(src/filename)
        before=manifest(sc)
        selected=[]
        for n in range(1 if glide else 5,9):
            b=n/8
            values=augment(p,b,glide)
            k='Blink.%02d'%n
            for tag,v in values.items():
                key=sc.objects[tag].data.shape_keys.key_blocks[k]
                key.data.foreach_set('co',np.ascontiguousarray(v,dtype='f').ravel())
                sc.objects[tag].data.update()
            selected.append(k)
        sc['action_note']=('Early glide. ' if glide else 'Closed test. ')+'Upper return only. '+', '.join(selected)
        bpy.context.view_layer.update()
        assert_same(before,manifest(sc),set(values))
        if check:
            sc.frame_set(14)
            capture(sc,out/(p+'-closed.png'),'front',(640,304),12)
        else:
            save=out/filename
            if save.exists():
                raise FileExistsError(save)
            bpy.ops.wm.save_as_mainfile(filepath=str(save),compress=True)
            sc=load_source(save)
            post=manifest(sc)
            print('RELEASE',p,assert_same(before,post,set(values)),flush=True)
            for tag in values:
                pre,after=(m['objects'][tag] for m in (before,post))
                assert all(pre[k]==after[k] for k in pre if k!='keys')
                changed=[k for k,v in pre['keys'] if v!=dict(after['keys'])[k]]
                assert sorted(changed)==sorted(selected)
                print('KEYS',p,tag,changed,flush=True)
            writejson(out/(p+'-mono-manifest.json'),post)

def fold_trace(p,frame,side,kind,ring):
    upper=ring[:31,:129].astype(float)
    x=upper[0,:,0]
    t=(x-x[0])/(x[-1]-x[0])
    rows=[]
    for pc in range(20,81):
        j=int(np.searchsorted(t,pc/100))
        w=(pc/100-t[j-1])/(t[j]-t[j-1])
        line=lerp(upper[:,j-1],upper[:,j],w)
        # Keep constant x and use the D,z plane on the closed return.
        assert np.ptp(line[8:30,0])<.00001
        d=np.diff(line[8:31,1:],axis=0)
        orientation=np.arctan2(-d[:,0],d[:,1])
        turn=abs(np.diff(np.unwrap(orientation)))*180/np.pi
        steps=d[1:21,1]
        rows.append(dict(subject=p,frame=frame,side=side,case=kind,station=pc,
            min_dz=dec(steps.min()),backtrack_mm=dec(np.maximum(0,-steps).sum()),
            largest_turn_deg=dec(turn.max()),total_turn_deg=dec(turn.sum())))
    return rows

def trial(out,glide=False):
    out.mkdir(parents=True,exist_ok=True)
    pts=[]
    report=[]
    for p in SUBJECTS:
        for b in (np.arange(1,9)/8 if glide else (.625,.75,.875,1)):
            v,ids,eyes=pair(p,'mono',blink=b)
            fixed=augment(p,b,glide)['H02.Surface']
            tree,fs=build_tree(fixed,ids)
            a=contact(fixed,ids,eyes,b==1,tree,fs)
            for ix,(s,e) in zip(ids,eyes.items()):
                gauge=inside(layers(e,fixed[ix],anterior=True),tree)
                report.append(dict(subject=p,blink=b,side=s,**a,**gauge))
                if b==1:
                    for name,V in [('focus',v),('release',fixed)]:
                        pts+=fold_trace(p,14,s,name,V[ix])
            print('TRIAL',p,b,a['valid_contact'],a['first_pairs'],gauge,flush=True)
    writecsv(out/'local.csv',report)
    writecsv(out/'trace.csv',pts)

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    if args[0]=='test':
        trial(Path(args[1]),'glide' in args)
    else:
        write(Path(args[0]).resolve(),Path(args[1]).resolve(),'preview' in args,'glide' in args)
