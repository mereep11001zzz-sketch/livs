"""Photograph saved C++ positions. No dynamics, keyframe curves or retiming in Blender."""
import csv, gzip, hashlib, sys, struct
from pathlib import Path as P

import bpy as b
sys.path.insert(0, str(P(__file__).resolve().parent))
from film import lighting, camera, mat, geo, use_mat, shot, AQUA, CORAL, ROCK, HOME
from mathutils import Vector

DECK = HOME/'native'
TRIALS = {r['kind']+'_'+r['trial']: r for r in csv.DictReader(open(DECK/'trials.csv'))}
SERIES = ['cloth_base','cloth_no_wind','hair_base','hair_no_wind']
TESTS = [k+'_'+trial for k in ('cloth','hair') for trial in ('dt60','coarse','fine','iter4','pass_through')]


def load(folder, key):
    row = TRIALS[key]
    nx, ny = int(row['nx']), int(row['ny'])
    raw = (folder/'raw'/key/'frames.f64').read_bytes()
    assert hashlib.sha256(raw).hexdigest() == row['trajectory_sha'], key
    data = list(struct.iter_unpack('<6d', raw))
    frames = [data[j:j+nx*ny] for j in range(0,len(data),nx*ny)]
    with gzip.open(DECK/'traces'/(key+'.csv.gz'), 'rt') as f:
        traces = {round(float(r['t_s'])*60): r for r in csv.DictReader(f)
                  if int(r['step'])%(int(row['hz'])//60)==0}
    stamps = [row['trajectory_sha']]*len(frames)
    if row['trial']=='no_wind':
        base, prev, sha = load(folder, row['kind']+'_base')
        assert len(frames)==91 and frames[0]==base[30]
        frames = base[:30]+frames
        traces = {i:prev[i] for i in range(31)} | traces
        stamps = sha[:30]+stamps
    assert len(frames)==len(traces)==len(stamps)==121
    return frames,traces,stamps


def cable(name, material, n, radius):
    path=b.data.curves.new(name, 'CURVE')
    path.dimensions='3D'
    path.bevel_depth=radius
    path.bevel_resolution=3
    s=path.splines.new('POLY')
    s.points.add(n-1)
    ob=b.data.objects.new(name, path)
    b.context.collection.objects.link(ob)
    use_mat(ob, material)
    def update(xyz):
        assert len(xyz)==len(s.points)
        for el,v in zip(s.points,xyz): el.co=(*v[:3],1.)
    return update


def photograph(folder, key, dest, log, test=False, match=False):
    b.ops.wm.read_factory_settings(use_empty=True)
    row=TRIALS[key]
    s=b.context.scene
    s.unit_settings.system='METRIC'
    frames, logs, stamps=load(folder, key)
    shape=(DECK/'input'/row['shape']).read_text().splitlines()[0].split()
    nx,ny=map(int,shape[3:5])
    center=Vector(list(map(float,shape[5:8])))
    radius=float(shape[8])
    hair=row['kind']=='hair'
    if hair:
        target,d,width=(.002,0,.325),(.15,-1,.24),.735
        if match or key in TESTS:target,width=(.038,0,.325),1.015
    else:
        target,d,width=(0,-.08,.254),(1,-.68,.64),.668
        if match or key in TESTS:target,width=(0,-.12,.254),.707
    lighting(s,target,576,18)
    camera(s,target,d,width)
    rock=mat('Contact surface',ROCK)
    b.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=radius)
    collider=b.context.object
    use_mat(collider,rock)
    for p in collider.data.polygons:p.use_smooth=True
    if hair:
        board=geo('Root carrier',[(-.24,-.045,.52),(.24,-.045,.52),(.24,.045,.52),(-.24,.045,.52)],
                  [(0,1,2,3)],rock)
        strands=[cable('ID '+str(101+j), mat(str(j),CORAL if j%2 else AQUA),nx,.0026)
                 for j in range(ny)]
    else:
        faces=[]
        for y in range(ny-1):
            for x in range(nx-1):
                a=x+nx*y
                faces.extend([(a,a+1,a+nx+1),(a,a+nx+1,a+nx)])
        cloth=geo('Solver faces',[v[:3] for v in frames[0]],faces,mat('Weave',AQUA))
        for p in cloth.data.polygons:p.use_smooth=True
        rail=cable('Kinematic row',mat('Anchors',CORAL),nx,.0025)
    indices=[48] if test else (range(61) if key in SERIES and not match else [23,35,44,49,60])
    for j in indices:
        state=frames[j*2]
        record=logs[j*2]
        assert abs(float(record['t_s'])-j/30)<1.e-9
        collider.location=center+Vector([float(record['o'+a]) for a in 'xyz'])
        if hair:
            board.location=Vector([float(record['p'+a]) for a in 'xyz'])
            for i,line in enumerate(strands):line(state[i*nx:(i+1)*nx])
        else:
            for a,v in zip(cloth.data.vertices,state):a.co=v[:3]
            cloth.data.update()
            rail(state[:nx])
        b.context.view_layer.update()
        name=row["kind"]+"_match" if match else key
        shot(s,dest/name/f'{j+1:03d}.png',name,j+1,'solver',log,stamps[j*2])


def main():
    mode,inputs,output,*cases=sys.argv[sys.argv.index('--')+1:]
    assert mode in ('native','testcpu','match')
    folder=P(inputs).resolve()
    dest=P(output).resolve()
    dest.mkdir(exist_ok=True,parents=True)
    with (dest/(mode+'.jsonl')).open('a') as fp:
        for key in cases or (['cloth_base','hair_base'] if mode=='match' else SERIES+TESTS):
            if key not in SERIES+TESTS: raise ValueError(key)
            photograph(folder,key,dest,fp,mode=='testcpu',mode=='match')


if __name__=='__main__':main()
