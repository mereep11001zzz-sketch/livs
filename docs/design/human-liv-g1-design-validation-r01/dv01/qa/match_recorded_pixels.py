"""Use a recorded R09 reading only on exactly identical displayed pixels.

Date and time metadata in a Blender PNG may differ. No coordinate fitting.
"""
import argparse
from hashlib import sha256
from pathlib import Path
from PIL import Image
from layer_replay import DV,readj,digest
from cut import json_save


def pixel_hash(path,n):
    with Image.open(path) as f:
        if f.mode!='RGBA' or f.size!=(n,n):
            raise ValueError(f'Unexpected display buffer: {path.name}')
        return sha256(f.tobytes()).hexdigest()


def repeat(snapshot,cache,output):
    if output.exists():
        raise FileExistsError('Choose a new output path for the replayed reading')
    rec=readj(snapshot/'readback.json')
    pid=rec['person']
    if pid not in ('M01','F01') or rec['revision']!='r09':
        raise ValueError('This check applies to the two R09 sources only')
    origin=DV/pid/'r09'
    default=readj(origin/'readback.json')
    for folder,info in [(snapshot,rec),(origin,default)]:
        for key,name in [('cameras_sha256','cameras.json'),('landmarks_sha256','landmarks.json'),('blend_sha256','study.blend')]:
            if info[key]!=digest(folder/name):
                raise ValueError(f'File does not match its readback: {name}')
    for key in ['blender','cameras_sha256','landmarks_sha256','person','revision']:
        if rec[key]!=default[key]:
            raise ValueError(f'Mismatch in {key}')
    def signatures(info):
        return {(frame,mesh):d['geometry_sha256'] for frame,objects in info['frames'].items()
                for mesh,d in objects.items()}
    if signatures(default)!=signatures(rec):
        raise ValueError('Changed evaluated mesh or pose')
    reading=readj(origin/'render-points.json')
    fn='1-art_head.png'
    fixed=origin/'renders'/fn
    photo=cache/fn
    ticket=readj(photo.with_suffix('.json'))
    checks=dict(frame=1,view='art_head',person=pid,revision='r09',n=reading['n'],samples=48,
                camera_sha256=rec['cameras_sha256'],study_sha256=rec['blend_sha256'],png_sha256=digest(photo))
    if not all(ticket[k]==v for k,v in checks.items()) or digest(fixed)!=reading['render_sha256']:
        raise ValueError('Wrong source or render receipt')
    pixels=pixel_hash(fixed,reading['n'])
    if pixel_hash(photo,reading['n'])!=pixels:
        raise ValueError('Changed RGBA. Read this image independently instead.')
    reading['replayed_from']=dict(person=pid,revision='r09',record=digest(origin/'render-points.json'),
        image=reading['render_sha256'],pixel_sha256=pixels,study=default['blend_sha256'],
        repeat_study=rec['blend_sha256'],changed_pixels=0)
    reading['render_sha256']=checks['png_sha256']
    json_save(output,reading)
    print(pid,'replayed',len(reading['pixels']),'records on identical pixels',pixels)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('study',type=Path)
    parser.add_argument('renders',type=Path)
    parser.add_argument('destination',type=Path)
    args=parser.parse_args()
    repeat(args.study,args.renders,args.destination)
