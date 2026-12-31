"""Independent film calibration and an intentionally mislabeled-view negative."""
from geometry import BASE,CFG,VIEWS,project,load_mesh,np,Image,table
import json
from hashlib import sha256

def mask(p):
    with Image.open(p) as im:
        assert im.mode=='RGBA' and im.size==(640,640)
        return np.asarray(im)[:,:,3]>=128

def bounds(m):
    y,x=np.nonzero(m)
    return [int(t) for t in (x.min(),y.min(),x.max(),y.max())]

def dims(m):
    x,y,X,Y=bounds(m)
    return [(X+1-x)*.25,(Y+1-y)*.25]

def cross_check(images):
    faults=[]
    for key,expect in [('front',90.4),('back',90.4),('left',68.9),('right',68.9)]:
        width,height=dims(images[key])
        if abs(width-expect)>.5 or abs(height-140)>.5:
            faults.append('dimensions_'+key)
    for a,b in [('front','back'),('right','left')]:
        left,right=images[a],np.fliplr(images[b])
        if (left&right).sum()/(left|right).sum()<.99:
            faults.append('opposed_'+a+'_'+b)
    return faults

def evaluate():
    truth=BASE/'judge/form/truth'
    public=BASE/'inputs/form'
    v,f=load_mesh(truth/'mesh.json')
    hashes={**json.loads((truth/'visible-projections.json').read_text()),**json.loads((truth/'hidden/projections.json').read_text())}
    masks={}
    checks=[]
    for name,w in VIEWS.items():
        p=(public if name in CFG['views'] else truth/'hidden')/(name+'.png')
        assert sha256(p.read_bytes()).hexdigest()==hashes[name]['sha256']
        assert hashes[name]['projection_error_px']<.002
        raster=masks[name]=mask(p)
        # 2x binary projection is independent of Blender's renderer.
        proj=project(v,f,w).reshape(640,2,640,2).sum(axis=(1,3))>=2
        iou=float((raster&proj).sum()/(raster|proj).sum())
        delta=int(abs(np.array(bounds(proj))-bounds(raster)).max())
        assert iou>.98 and delta<=2
        checks.append({'view':name,'width_mm':dims(raster)[0],'height_mm':dims(raster)[1],
               'blender_alpha_vs_projection_iou':iou,'max_bound_error_px':delta,
               'max_axis_projection_error_px':hashes[name]['projection_error_px']})
    assert not cross_check(masks)
    # Relabel existing frames in memory only. The original images and calibration remain immutable.
    scrambled=dict(masks,right=masks['front'])
    errors=cross_check(scrambled)
    assert set(errors)=={'dimensions_right','opposed_right_left'}
    return checks,errors

if __name__=='__main__':
    checks,errors=evaluate()
    table(BASE/'judge/form/film-check.csv',checks)
    print('Minimum overlap',min(row['blender_alpha_vs_projection_iou'] for row in checks))
    print('Max boundary error px',max(row['max_bound_error_px'] for row in checks))
    print('Four source views accepted. Front substituted for right rejected by',errors)
