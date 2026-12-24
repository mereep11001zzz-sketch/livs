"""One extra shape with an interior sector hollowed away from the four outline extrema."""
from geometry import BASE,P,Assessor,load_mesh,np,persist
import sys

def alter(v,preserve=False):
    x,y,z=v.T
    theta=np.arctan2(y,x)
    dt=(theta-3.86+np.pi)%(2*np.pi)-np.pi
    weight=(np.maximum(0,1-(dt/.50)**2)*np.maximum(0,1-((z-48)/31)**2))**3
    if preserve:
        # The source loft has 144 vertices per horizontal ring and one vertex at each pole.
        # Freeze a margin about the four extreme supports; do not change the cameras or scores.
        rings=v[1:-1,:2].reshape(-1,144,2)
        margin=np.minimum(rings-rings.min(axis=1,keepdims=True),
                          rings.max(axis=1,keepdims=True)-rings).min(axis=2)
        ramp=np.clip((margin.ravel()-1.2)/4,0,1)
        weight[1:-1]*=ramp*ramp*(3-2*ramp)
    changed=v.copy()
    changed[:,:2]*=(1-14.0*weight/np.maximum(1,np.hypot(x,y)))[:,None]
    return changed

if __name__=='__main__':
    truth=load_mesh(BASE/'judge/form/truth/mesh.json')
    v,f=truth
    alt=alter(v,len(sys.argv)>2 and sys.argv[2]=="preserve")
    results=Assessor(v,f).measure(alt,f)
    persist(P(sys.argv[1]),results)
    print('max_shift_mm',np.linalg.norm(v-alt,axis=1).max())
    print('changed_vertices',np.sum(np.any(v!=alt,axis=1)))
    print('front right back left',*[results['views'][k]['iou'] for k in ('front','right','back','left')])
    print('gates',results['gates'])
    print('summary',results['summary'])
