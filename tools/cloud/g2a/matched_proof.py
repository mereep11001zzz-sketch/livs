"""Matched P0 review: reuse the original control plates without reshooting."""
import argparse
from pathlib import Path
import secrets
from common import DOCS, load, save, require, file_sha
from proof import plate, tile, write, close_views, main_views, section_views
from study import readback


def draw(folder,dest,keyfile,replay):
    deck=DOCS/'stage1/review'
    original=load(deck/'key.json')
    if replay:
        key=load(keyfile)
        labels=key['input_order']
        pair=key['control']
    else:
        rng=secrets.SystemRandom()
        labels=['K','M']
        pair=['fork','notch']
        rng.shuffle(labels)
        rng.shuffle(pair)
    dest.mkdir(exist_ok=False,parents=True)
    _,graph,_,a=readback(folder)
    raw=folder/'renders'
    source=load(folder/'images.json')
    require(source['shape']==graph['geometry_sha'],'wrong shape ID')
    for name,h in source['images'].items():
        require(file_sha(raw/name)==h,'wrong source pixels')
    write(dest/'M-views.jpg',main_views(raw,'M'))
    write(dest/'M-local.jpg',close_views(raw,'M'))
    write(dest/'M-cuts.png',section_views(a,'M'))
    im=plate(944,504,'G2a   /   CTL','独立対照    ・    左右を比較')
    for j,frame in enumerate(pair):
        tile(im,raw/(frame+'.png'),18+j*459,66,448,384,'AB'[j])
    write(dest/'M-control.jpg',im)
    hashes={k:file_sha(deck/k) for k,h in original['plates'].items() if k.startswith('K-')}
    require(all(hashes[k]==original['plates'][k] for k in hashes),'wrong controls')
    hashes.update({p.name:file_sha(p) for p in sorted(dest.iterdir())})
    actual=dict(input_order=labels,names={'K':'direct','M':'field-local'},control=pair,
                shapes={'K':original['shapes']['K'],'M':graph['geometry_sha']},plates=hashes)
    if replay:
        print('same display files and geometry',actual==key)
    else:
        save(keyfile,actual)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ('folder','dest','keyfile'):
        cli.add_argument(k,type=Path)
    cli.add_argument('--replay',action='store_true')
    draw(**vars(cli.parse_args()))
