"""Verify actual raster marker projections against an independent orthographic formula.
This is a calibration gate, never a human model/visual/game acceptance gate."""
from pathlib import Path
from copy import deepcopy
import hashlib,json,sys,math
import numpy as np
from PIL import Image
P=Path(__file__).parent
axes={
'front':((-1,0,0),(0,0,1),(0,1,0)),
'anatomical_left':((0,-1,0),(0,0,1),(-1,0,0)),
'anatomical_right':((0,1,0),(0,0,1),(1,0,0)),
'back':((1,0,0),(0,0,1),(0,-1,0)),
'top':((1,0,0),(0,1,0),(0,0,1)),
'bottom':((-1,0,0),(0,1,0),(0,0,-1))}
def require(ok,message):
    if not ok: raise ValueError(message)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def path_under(root, name):
    require(isinstance(name,str) and not Path(name).is_absolute(),'absolute path')
    x=(root/name).resolve()
    require(root.resolve() in x.parents and x.is_file(),'missing or outside file')
    return x
def validate(m,root=P):
    require(m['mode']=='synthetic' and m['schema']=='LIVS_PROJECTION_CALIBRATION_R01','wrong fixture scope')
    require(m['units']=='m','units')
    require(m['size_px'][0]==m['size_px'][1] and m['size_px'][0]>0,'square calibration frame')
    S=float(m['ortho_scale_m']); require(math.isfinite(S) and S>0,'scale')
    pix=m['size_px'][0];C=np.array(m['center_m'])
    require(np.isfinite(C).all() and C.shape==(3,),'center')
    require(sha(path_under(root,m['source']))==m['source_sha256'],'source digest')
    pts={p['id']:p for p in m['points']}
    require(len(pts)==len(m['points'])>=5,'point IDs')
    require(len({tuple(p['rgb']) for p in pts.values()})==len(pts),'color IDs')
    require(len(m['views'])==6 and {v['view'] for v in m['views']}==set(axes),'view coverage')
    require(len({v['normal'] for v in m['views']})==6 and len({v['markers'] for v in m['views']})==6,'duplicate view file')
    result=[]
    for v in m['views']:
        require(v['asset_id']==m['asset_id'] and v['pose_id']==m['pose_id'],'asset/pose mismatch')
        require(v['source_sha256']==m['source_sha256'],'source mismatch')
        require(v['camera_type']=='ORTHO' and abs(v['ortho_scale_m']-S)<1e-6 and v['size_px']==m['size_px'],'camera settings')
        require(np.allclose(v['center_m'],C,atol=1e-6),'frame center')
        B=np.array(v['basis'])
        require(B.shape==(3,3) and np.isfinite(B).all(),'basis shape')
        require(np.allclose(B@B.T,np.eye(3),atol=1e-6) and abs(np.linalg.det(B)-1)<1e-6,'nonorthonormal or mirrored basis')
        require(np.allclose(B,axes[v['view']],atol=1e-6),'direction label mismatch')
        require(set(v['projection_px'])==set(pts),'missing point projection')
        for k in ('normal','markers'):
            pxfile=path_under(root,v[k])
            require(sha(pxfile)==v[k+'_sha256'],'image digest')
            with Image.open(pxfile) as im:
                require(im.format=='PNG' and im.size==tuple(m['size_px']),'image format/size')
                im.verify()
        arr=np.array(Image.open(root/v['markers']).convert('RGB'),dtype=np.int16)
        for id,p in pts.items():
            xyz=np.array(p['xyz_m']);require(xyz.shape==(3,) and np.isfinite(xyz).all(),'invalid point')
            dot=B@(xyz-C)
            expected=np.array([pix/2-.5+dot[0]*pix/S,pix/2-.5-dot[1]*pix/S])
            projected=np.array(v['projection_px'][id])
            e_ndc=float(np.linalg.norm(expected-projected))
            require(e_ndc<.01,'analytic/NDC disagreement')
            rgb=np.array(p['rgb'],dtype=np.int16)
            mask=np.max(np.abs(arr-rgb),axis=-1)<55
            iy,ix=np.where(mask)
            require(8<=len(ix)<=1000,'marker absent or multiple/oversized')
            centroid=np.array([ix.mean(),iy.mean()])
            e_px=float(np.linalg.norm(centroid-expected))
            require(e_px<=1.5,'raster marker position mismatch')
            result.append({'view':v['view'],'point_id':id,'analytic_px':expected.tolist(),'blender_ndc_px':projected.tolist(),'raster_centroid_px':centroid.tolist(),'ndc_error_px':e_ndc,'raster_error_px':e_px})
    return result
if __name__=='__main__':
    m=json.loads((P/'manifest.json').read_text())
    rows=validate(m)
    tests=[{'id':'PV01','pass':True,'description':'6 x 5 actual rendered marker projections + source/image hashes'}]
    def reject(id,desc,fn):
        n=deepcopy(m);fn(n)
        try: validate(n)
        except (ValueError,KeyError,TypeError) as e: tests.append({'id':id,'pass':True,'description':desc,'rejected':str(e)})
        else: raise AssertionError(id)
    reject('PV02','missing anatomical left',lambda a:a['views'].pop(1))
    reject('PV03','duplicated view label',lambda a:a['views'][1].update(view='front'))
    reject('PV04','swapped side label',lambda a:(a['views'][1].update(view='anatomical_right'),a['views'][2].update(view='anatomical_left')))
    reject('PV05','mirrored camera basis',lambda a:a['views'][0]['basis'].__setitem__(0,[1,0,0]))
    reject('PV06','mixed asset',lambda a:a['views'][1].update(asset_id='OTHER'))
    reject('PV07','mixed pose',lambda a:a['views'][1].update(pose_id='OTHER'))
    reject('PV08','mixed source SHA',lambda a:a['views'][1].update(source_sha256='0'*64))
    reject('PV09','wrong scale',lambda a:a['views'][1].update(ortho_scale_m=1.1))
    reject('PV10','perspective instead of ortho',lambda a:a['views'][1].update(camera_type='PERSP'))
    reject('PV11','shifted frame',lambda a:a['views'][1].update(center_m=[0,.1,.45]))
    reject('PV12','wrong source digest',lambda a:a.update(source_sha256='0'*64))
    reject('PV13','missing image',lambda a:a['views'][1].update(markers='absent.png'))
    reject('PV14','modified image digest',lambda a:a['views'][1].update(markers_sha256='0'*64))
    reject('PV15','wrong point coordinates',lambda a:a['views'][1]['projection_px']['P1_RIGHT_HIGH'].__setitem__(0,100))
    reject('PV16','scope confusion: cannot label a fixture production',lambda a:a.update(mode='production'))
    reject('PV17','duplicate raster reused',lambda a:a['views'][1].update(markers=a['views'][0]['markers']))
    # Swap two actual marker files and hashes; unchanged canonical projection must fail raster check.
    def swap(a):
        for k in ('markers','markers_sha256'):
            a['views'][1][k],a['views'][2][k]=a['views'][2][k],a['views'][1][k]
    reject('PV18','swapped actual marker rasters even with valid hashes',swap)
    result={'scope':'synthetic nonhuman Blender calibration, not human/game acceptance','pass':len(tests),'total':len(tests),'projection_count':len(rows),'max_ndc_error_px':max(r['ndc_error_px'] for r in rows),'max_raster_error_px':max(r['raster_error_px'] for r in rows),'tests':tests,'projections':rows}
    (P/'validation-result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('tests','projections')},indent=2))
