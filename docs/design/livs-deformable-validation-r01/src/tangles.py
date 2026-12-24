"""Separate Blender BVH audit of saved native cloth coordinates, independent of the C++ solver."""
from mathutils.bvhtree import BVHTree
import csv, struct, sys, hashlib
from pathlib import Path as P

folder, target=sys.argv[sys.argv.index('--')+1:]
home=P(__file__).resolve().parents[1]
with open(target,'x') as out:
    w=csv.writer(out,lineterminator='\n')
    w.writerow(['trial','t_s','nonadjacent_triangle_pairs','one_pair_i','one_pair_j'])
    for r in csv.DictReader(open(home/'native/trials.csv')):
        if r['kind']!='cloth' or r['trial'] not in ('base','no_wind','dt60','fine','coarse','iter32','pass_through'):
            continue
        nx,ny=int(r['nx']),int(r['ny'])
        faces=[]
        for a in range(nx*ny):
            if a%nx<nx-1 and a//nx<ny-1:
                faces.extend([(a,a+1,a+1+nx),(a,a+nx+1,a+nx)])
        raw=(P(folder)/'raw'/('cloth_'+r['trial'])/'frames.f64').read_bytes()
        assert hashlib.sha256(raw).hexdigest()==r['trajectory_sha']
        points=[v[:3] for v in struct.iter_unpack('<6d',raw)]
        peak=total=0
        for first in range(0,len(points),nx*ny):
            p=points[first:first+nx*ny]
            surf=BVHTree.FromPolygons(p,faces,all_triangles=True,epsilon=0)
            pairs=sorted((i,j) for i,j in surf.overlap(surf) if i<j and not set(faces[i]).intersection(faces[j]))
            t=float(r['start_s'])+first/(nx*ny*60)
            assert t>0 or not pairs
            peak=max(peak,len(pairs))
            total+=bool(pairs)
            w.writerow([r['trial'],round(t,8),len(pairs),*(pairs[0] if pairs else ['',''])])
        print('Independent triangle check',r['trial'],'frames with hits',total,'peak',peak)
