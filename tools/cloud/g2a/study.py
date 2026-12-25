"""G2a static geometry entry point. New output directories only."""
import argparse
from pathlib import Path
import time
import numpy as np
from common import ROOT, DOCS, require, save, publish, load, digest, file_sha
from build import build, archive, shape_sha, unpack
from structure import BASE

SOURCES=('common.py','structure.py','surfaces.py','branch.py','build.py','metrology.py',
         'protocol.json','registered.json')


def gate0():
    r=load(DOCS/'stage0/sources.json')
    cal=load(DOCS/'stage0/calibration.json')
    require(digest(cal)==r['measurements'] and cal['passed'],'calibration mismatch')
    for k,v in r['files'].items():
        require(file_sha(ROOT.parents[2]/k)==v,'preregistered file changed '+k)
    require(file_sha(DOCS/'stage0/independent.md')==
            'ee427e4b68f9073889226b9096d595c7670ade0f46fca8576a12f2c52424dc56','calibration signoff')


def source_sha():
    return digest({k:file_sha(ROOT/k) for k in SOURCES})


def generate(out,spec,method):
    gate0()
    out.mkdir(parents=True,exist_ok=False)
    start=time.monotonic()
    graph,solids,v,f=build(spec,method)
    arrays=archive(graph,solids,v,f)
    graph['geometry_sha']=shape_sha(arrays)
    graph['generator_sha']=source_sha()
    save(out/'input.json',spec)
    save(out/'graph.json',graph)
    publish(out/'geometry.npz',lambda file: np.savez_compressed(file,**arrays))
    save(out/'generation.json',dict(seconds=time.monotonic()-start,
         archive_sha256=file_sha(out/'geometry.npz'),normalized=digest(graph),
         surface_vertices=len(v),surface_triangles=len(f)))
    print(out,method,'surface',len(v),len(f),graph['geometry_sha'])


def readback(folder):
    gate0()
    spec,graph=load(folder/'input.json'),load(folder/'graph.json')
    info=load(folder/'generation.json')
    require(info['normalized']==digest(graph) and graph['input_sha']==digest(spec),'stale graph')
    require(file_sha(folder/'geometry.npz')==info['archive_sha256'],'archive changed')
    with np.load(folder/'geometry.npz',allow_pickle=False) as file:
        data=dict(file)
    require(str(data['revision'])==graph['body_revision'],'mixed revision')
    require(shape_sha(data)==graph['geometry_sha'],'geometry mismatch')
    solids=unpack(data)
    packed=archive(graph,solids,data['exterior_v'],data['exterior_f'])
    require(shape_sha(packed)==graph['geometry_sha'],'round-trip patch mismatch')
    return spec,graph,solids,data


def main():
    cmd=argparse.ArgumentParser(description=__doc__)
    sub=cmd.add_subparsers(dest='task',required=True)
    m=sub.add_parser('p0')
    m.add_argument('method',choices=['direct','field','field-local'])
    m.add_argument('out',type=Path)
    for k in ['read','measure','image']:
        a=sub.add_parser(k)
        a.add_argument('directory',type=Path)
    args=cmd.parse_args()
    if args.task=='p0':
        generate(args.out,BASE,args.method)
    elif args.task=='read':
        print(readback(args.directory)[1]['geometry_sha'])
    elif args.task=='measure':
        from audit import run
        run(args.directory, *readback(args.directory))
    elif args.task=='image':
        from plates import capture
        capture(args.directory,*readback(args.directory))


if __name__=='__main__':
    main()
