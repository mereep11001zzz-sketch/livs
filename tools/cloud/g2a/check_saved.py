"""Verify saved P0 evidence and reopen in separate Blender processes, without generating."""
from pathlib import Path
import argparse
import tempfile
from common import DOCS, RULES, ROOT, load, save, require, digest, file_sha
from study import readback, source_sha
from plates import inspect

# The first two records predate the isolation of the field-only change.
FIRST='629a6cdc1a0a996745915560459be29a13deda2e3d41dcd3178d51c4b5bc8301'


def run(output):
    stage=DOCS/'stage1'
    review=stage/'review'
    shots={}
    for mapping in ('key.json','matched-key.json'):
        key=load(review/mapping)
        for name,h in key['plates'].items():
            require(file_sha(review/name)==h,'published plate mismatch '+name)
            shots[name]=h
        for label,method in key['names'].items():
            require(load(stage/method/'graph.json')['geometry_sha']==key['shapes'][label],
                    'unexpected subject '+label)
    out={}
    for method in ('direct','field-local','field'):
        folder=stage/method
        spec,g,_,_=readback(folder)
        generation=load(folder/'generation.json')
        check=load(folder/'contact.json')
        measurements=load(folder/'measure.json')
        images=load(folder/'images.json')
        require(g['method']==method and g['input_sha']==load(DOCS/'stage0/sources.json')['canonical']['P0'],
                'wrong method or input')
        require(g['generator_sha']==(source_sha() if method=='field-local' else FIRST),'generator version')
        require(not measurements['failures'] and
                digest(measurements)==load(folder/'measurement-time.json')['normalized'],'measurement mismatch')
        require(check['passed'] and check['geometry_sha256']==generation['archive_sha256']
                and check['checker_sha256']==file_sha(ROOT/'contact_audit.py'),'contact record')
        require(g['geometry_sha']==images['shape']==measurements['geometry_sha']
                and g['body_revision']==measurements['body_revision']==images['revision']
                and measurements['input_sha']==digest(spec) and images['camera']==digest(RULES['camera']),
                'geometry, measures or shots from a different revision')
        with tempfile.TemporaryDirectory(dir=output.parent) as scratch:
            temp=Path(scratch)/'read'
            inspect(folder,temp,g)
            for record in ('reload.json','inventory.json'):
                require(load(folder/record)==load(temp/record),'separate readback mismatch '+record)
        scene=load(folder/'reload.json')
        out[method]=dict(input=digest(spec),revision=g['body_revision'],graph=digest(g),
                         generator=g['generator_sha'],geometry=g['geometry_sha'],
                         archive=generation['archive_sha256'],measured=digest(measurements),
                         master=file_sha(folder/'model.blend'),reopened=digest(scene),
                         inventory=digest(load(folder/'inventory.json')),external=scene['external'],
                         meshes=scene['checked_meshes'],cameras=len(scene['cameras']),
                         export_max_m=scene['export_max_m'])
        print(method,g['geometry_sha'],scene['checked_meshes'],'meshes')
    save(output,dict(check='stored P0 only; no regeneration or rerender',distinct_review_files=len(shots),
                     review_digest=digest(shots),readback=out))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('output',type=Path,help='a new report on the same filesystem as the checkout')
    run(**vars(ap.parse_args()))
