"""Screen-space visibility of the approved illustration. No hair meshes or inferred follicles."""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import open_file,readj,writej,objhash
from optic import SOURCE, FACE_N, reg, source_xy
from cut import table

# Original pixel centres in the two fixed R04 crops. Trace at 2x with a 10 px grid.
BORDER={
    'M01':[(60,201),(59,183),(61,162),(63,145),(66,129),(69,106),(76,99),(87,99),
           (90,91),(96,87),(104,83),(114,82),(126,84),(137,87),(146,88),(153,85),
           (160,82),(166,84),(179,81),(192,82),(202,82),(210,86),(216,94),(223,106),
           (226,121),(229,144),(231,165),(233,183),(232,202)],
    'F01':[(98,215),(99,199),(98,186),(100,172),(103,162),(111,153),(119,139),
           (125,125),(128,108),(135,95),(141,85),(148,81),(159,79),(169,79),
           (177,81),(189,78),(201,79),(213,81),(224,88),(232,96),(239,108),(243,122),
           (248,134),(250,151),(252,165),(254,179),(253,197)]
}
# From the right endpoint of BORDER clockwise around the regions outside the visibility window.
CLOSURE={
    'M01':[(239,193),(242,176),(244,163),(252,160),(285,159),(285,-1),(-1,-1),
           (-1,158),(39,160),(48,164),(51,183),(53,197)],
    'F01':[(260,179),(265,169),(272,173),(277,188),(273,209),(267,218),(264,225),
           (264,340),(340,340),(340,-1),(-1,-1),(-1,340),(88,340),(87,223),(90,216)]
}
WISP={'M01':[(88,96),(90,101),(95,106),(101,109),(96,104),(93,99),(92,89)],
      'F01':[]}


def run(root,dest):
    meta=readj(root/'readback.json')
    assert meta['blend_sha256']==objhash(root/'study.blend')
    assert meta['cameras_sha256']==objhash(root/'cameras.json')
    assert objhash(SOURCE)==readj(Path(__file__).resolve().parents[1]/'inputs.json')['files']['human-liv-adult-reference-r02/original-concept.png']['sha256']
    s=open_file(root/'study.blend')
    s.frame_set(1)
    body=s.objects['Body'].evaluated_get(bpy.context.evaluated_depsgraph_get())
    cam=readj(root/'cameras.json')['art_head']
    u,v,w=np.array(cam['uvw'])
    pid=meta['person']; origin=reg(pid)[0]
    eye=np.array(cam['center_mm'])+w*cam['d_mm']
    to=body.matrix_world
    back=to.inverted()
    start=back@Vector(eye*.001)
    rays=[]
    for j,(x,y) in enumerate(BORDER[pid]):
        for move,dx,dy in [('nominal',0,0),('west',-4,0),('east',4,0),('north',0,-4),('south',0,4)]:
            xy=np.array([x+dx,y+dy])
            vec=(xy-origin)*[1,-1]/FACE_N + np.array(cam['shift'])
            through=vec*cam['width_mm']
            d_world=u*through[0]+v*through[1]-w*cam['d_mm']
            direction=(back.to_3x3()@Vector(d_world)).normalized()
            ok,loc,no,i=body.ray_cast(start,direction,distance=4.)
            r=dict(person=pid,revision=meta['revision'],id=j+1,probe=move,x_px=int(xy[0]),y_px=int(xy[1]),
                   hits_body=ok,X_mm='',Y_mm='',Z_mm='',face_index='',cos_incidence='',return_px='')
            if ok:
                p=np.asarray(to@loc,dtype=float)*1000.
                miss=float(np.linalg.norm(source_xy(pid,cam,p,True)-xy))
                assert miss<.004
                r.update(X_mm=round(p[0],4),Y_mm=round(p[1],4),Z_mm=round(p[2],4),face_index=i,
                         cos_incidence=round(-no.dot(direction),6),return_px=round(miss,7))
            rays.append(r)
    dest.mkdir(exist_ok=True,parents=True)
    table(dest/'screen-rays.csv',rays)
    report=dict(person=pid,revision=meta['revision'],study_sha256=meta['blend_sha256'],
        artwork_sha256=objhash(SOURCE),art_camera=cam,border=BORDER[pid],close=CLOSURE[pid],wisp=WISP[pid],
        origin='Approved face crop, pixel centres. Approximate screen boundary, four cardinal offsets of 4 px.',
        visibility='Hide the region on the hairless render only. Preserve the artwork. Never treat the edge or projected ray as a follicle.',
        probes=len(rays),nominal=len(BORDER[pid]),hit=sum(r['hits_body'] for r in rays if r['probe']=='nominal'),
        misses_any_offset=sorted({r['id'] for r in rays if not r['hits_body']}),
        max_reprojection_px=max(r['return_px'] for r in rays if r['hits_body']))
    writej(dest/'read.json',report)
    print(pid,'BOUNDARY',report['hit'],report['nominal'],report['misses_any_offset'],report['max_reprojection_px'])


if __name__=='__main__':
    run(*[Path(x).resolve() for x in sys.argv[sys.argv.index('--')+1:]])
