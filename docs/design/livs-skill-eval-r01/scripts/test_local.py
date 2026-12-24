"""Challenge the exploratory local metric with a new location, mesh density and a flat null case."""
import json
import sys
import numpy as np
from geometry import BASE,load_mesh,table,P
from local_error import profile
from seed_shape import mesh,R

def control(pitch):
    cfg=json.loads(R.read_text())
    cfg['samples']={'around':pitch,'between_rows':6}
    _,v,f,_=mesh(cfg)
    return np.array(v),np.array(f)

def score(reference,alternate,name):
    readings=profile(reference,alternate)
    peak=max(readings,key=lambda r:r['peak_rms_mm'])
    return {'check':name,'levels':len(readings),'max_rms_mm':peak['peak_rms_mm'],'z_mm':peak['z_mm']}

def challenge():
    reference=load_mesh(BASE/'judge/form/truth/mesh.json')
    coarse=control(110)
    v,f=coarse
    result=[score(reference,coarse,'same_recipe_coarser_mesh')]
    # A disjoint perturbation on an upper quadrant, with no vertex correspondence to the key.
    x,y,z=v.T
    theta=np.arctan2(y,x-3.)
    factor=np.maximum(0,1-((z-83)/12)**2)**3*np.maximum(0,1-((theta+.58)/.53)**2)**3
    dent=v.copy()
    dent[:,0]-=6*factor
    result.append(score(reference,(dent,f),'upper_quadrant_dent'))
    # A smaller change below the sampling scale tests the need for a separate topology test.
    small=v.copy()
    small[:,0]-=.1*factor
    result.append(score(reference,(small,f),'minor_0_1_mm_change'))
    assert all(r['levels']==45 for r in result)
    assert result[0]['max_rms_mm']<.35 and result[1]['max_rms_mm']>2 and result[2]['max_rms_mm']<.35
    return result

if __name__=='__main__':
    rows=challenge()
    table(P(sys.argv[1]),rows)
    print(*rows,sep='\n')
