"""One neutral-pose material comparison. All original topology and geometry remain locked."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edge import open_static,rgb,manifest,extract,token,writecsv,writejson,landmarks,capture
from eye import *
from recheck import motion_fingerprint
import bpy

SURFACES={'H02.Surface','Globe.R','Globe.L','Brow.R','Brow.L'}
def write_color(ob,col,alpha=None):
    if alpha is None:
        alpha=np.ones(len(col))
    packed=np.ascontiguousarray(np.c_[col,alpha],dtype='f')
    assert np.isfinite(packed).all() and packed.min()>=0 and packed.max()<=1
    ob.data.color_attributes['H02.Color'].data.foreach_set('color',packed.ravel())
    ob.data.update()
    return ob.data.materials[0].node_tree.nodes['Principled BSDF']

def revised(sc,p):
    sk=sc.objects['H02.Surface']
    v=extract(sk)
    shade=rgb(sk).astype(float)
    x,_,z=v.T.astype(float)
    x=abs(x)
    # Keep the perimeter, central bridge and most of the outer skin unchanged.
    radius=g(x,z,30,2,36,30)
    inner=g(x,z,16,7,10,12)
    orbit=g(x,z,32,10,17,7)
    cheek=g(x,z,32,-19,15,7)
    roll=g(x,z,32,-10,15,3)
    # Broad masks are attached to object space, never derived from image UVs.
    dark=(.50 if p=='M01' else .39)
    for mask,weights in [(radius,(.78,.68,.57)),(inner,(dark,dark+.08,dark+.06)),
                         (orbit,(.72,.72,.79)),(cheek,(1.08,.97,.89)),(roll,(1.17,1.57,1.78)),
                         (g(x,z,15,-5,10,10),(.80,.82,.89)),(g(x,z,32,6,9,3),(1.25,1.18,1.11))]:
        shade*=1+mask[:,None]*(np.asarray(weights)-1)
    _,ids,_=pair(p)
    mask=np.zeros(len(v))
    for ix in ids:
        mask[ix]=smooth(len(ix)-9,band(52),np.arange(len(ix)))[:,None]
    # Do not recolour the added surface, which already transitions into the sclera.
    original=rgb(sk)
    w=mask[:,None]
    new=np.where(w==0,original,lerp(original,shade,w))
    skin=write_color(sk,new)
    skin.inputs['Roughness'].default_value=.62
    skin.inputs['Specular IOR Level'].default_value=.16
    for s in SIDES:
        pad=sc.objects['Brow.'+s]
        t,h=np.meshgrid(np.linspace(0,1,91),np.linspace(-1,1,13),indexing='ij')
        border=smooth(.99,.32,abs(h))*smooth(-.008,.087,t)*smooth(1,.89,t)
        coverage=.045+.95*border**.49
        values=rgb(pad)*np.array((1.12,1.08,1.05))
        bsdf=write_color(pad,values,coverage.ravel())
        graph=pad.data.materials[0].node_tree
        vertex=next(n for n in graph.nodes if n.type=='VERTEX_COLOR')
        graph.links.new(vertex.outputs['Alpha'],bsdf.inputs['Alpha'])
        eye=sc.objects['Globe.'+s]
        x,y,z=extract(eye).astype(float).T
        u=np.hypot(x,z)/(STUDY[p][s]['irisD']/2)
        pupil=smooth(.47,.40,u)
        tint=np.array([.58,.59,.56]) if p=='F01' else np.array([.91,.88,.80])
        iris=lerp(rgb(eye)*tint,np.array([.007,.0022,.0009]),pupil[:,None])
        # Leave the back of the globe, including the pole, unchanged.
        pigment=lerp(rgb(eye),iris,np.where(y<0,smooth(1,.95,u),0)[:,None])
        optical=write_color(eye,pigment)
        optical.inputs['Coat Weight'].default_value=.28
        optical.inputs['Coat Roughness'].default_value=.082
        optical.inputs['Specular IOR Level'].default_value=.14
    sc['look_trial']='Neutral only | narrower brow base and warm periorbital pigment'
    bpy.context.view_layer.update()

def fixed(m):
    objects={k:{a:v for a,v in r.items() if a!='H02.Color' or k not in SURFACES} for k,r in m['objects'].items()}
    materials={m['objects'][k]['material'][0] for k in SURFACES}
    other={k:v for k,v in m['graphs'].items() if k not in materials}
    return token(dict(m,objects=objects,graphs=other))

def run(root,out,mode,src=None):
    out.mkdir(parents=True,exist_ok=True)
    rows=[]
    anchors=[]
    for p in SUBJECTS:
        scene=open_static(root/'edge'/(p+'-edge.blend'))
        old=manifest(scene)
        frozen=motion_fingerprint(scene)
        skin=rgb(scene.objects['H02.Surface'])
        save=(src or out)/(p+'-tone.blend')
        if src is None:
            assert not save.exists()
            revised(scene,p)
            bpy.ops.wm.save_as_mainfile(filepath=str(save.resolve()),compress=True)
        sc=open_static(save)
        assert motion_fingerprint(sc)==frozen
        assert 'look_trial' in sc
        new=manifest(sc)
        assert fixed(new)==fixed(old)
        assert all(k in SURFACES for k in new['objects'] if new['objects'][k]!=old['objects'][k])
        changed={k for k in new['objects'] if new['objects'][k]!=old['objects'][k]}
        assert changed==SURFACES
        before,ids,_=pair(p)
        keep=np.unique(np.r_[ids[:,-9:].ravel(),np.arange(len(before),len(skin))])
        delta=np.abs(skin-rgb(sc.objects['H02.Surface']))
        assert delta[keep].max()==0
        for side in SIDES:
            inputs=sc.objects['Brow.'+side].data.materials[0].node_tree.nodes['Principled BSDF'].inputs
            assert inputs['Alpha'].is_linked and inputs['Alpha'].links[0].from_socket.name=='Alpha'
        rows.append(dict(person=p,contract=token(new),geometry_and_unedited=fixed(new),
                         mesh_topology=frozen[-1],edited=' '.join(sorted(changed)),fixed_colors=len(keep),
                         maximum_fixed_rgb=float(delta[keep].max()),different_skin_colors=np.count_nonzero(delta.max(axis=1))))
        anchors.extend(landmarks(sc))
        writejson(out/(p+'-tone-manifest.json'),new)
        writecsv(out/'fixed.csv',rows)
        writecsv(out/'registration.csv',anchors)
        print('TONE',p,'held',fixed(new),'changed',sorted(changed),flush=True)
        if mode=='test':
            capture(sc,out/(p+'-test.png'),'front',(640,304),8)
        if mode=='regenerate':
            capture(sc,out/(p+'-tone-front.png'),'front',(840,400),16)
        if mode=='render':
            for shot in ['front','detail','oblique']:
                capture(sc,out/(p+'-tone-'+shot+'.png'),shot,(840,400),16)
            capture(sc,out/(p+'-base-front-001.png'),'front',(1280,608),56)
    assert (out/'registration.csv').read_bytes()==(ROOT/'data/edge/registration.csv').read_bytes()
    if mode in ('verify','regenerate'):
        ledger=ROOT/'data/tone'
        for file in list(ledger.glob('*-manifest.json'))+[ledger/'fixed.csv',ledger/'registration.csv']:
            assert file.read_bytes()==(out/file.name).read_bytes(),file.name

if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:]
    run(Path(a[0]).resolve(),Path(a[1]).resolve(),a[2],Path(a[3]).resolve() if len(a)>3 else None)
