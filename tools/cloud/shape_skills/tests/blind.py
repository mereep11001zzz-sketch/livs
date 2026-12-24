"""Prepare anonymous pixel montages; seal the key outside the reviewer directory."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import secrets
import sys

from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from geometry import save_json
import oracle


def tile(src):
    with Image.open(src) as f:
        rgba=f.convert('RGBA')
    bg=Image.new('RGB',rgba.size,(231,234,236))
    bg.paste(rgba,mask=rgba.getchannel('A'))
    return bg


def plate(cols,rows,dest,crop):
    w,h=crop[2]-crop[0],crop[3]-crop[1]
    result=Image.new('RGB',(len(cols)*w,len(rows)*h),(231,234,236))
    for i,folder in enumerate(cols):
        for j,key in enumerate(rows):
            pic=tile(folder/(key+'.png')).crop(crop)
            result.paste(pic,(i*w,j*h))
    result.save(dest,compress_level=3)
    return sha256(dest.read_bytes()).hexdigest()


def prepare(root,folder,journal):
    rand=secrets.SystemRandom()
    entries=[]
    for index in (0,1):
        src=root/str(index)
        for key,info in oracle.cases(index).items():
            raw=src/key/'raw'
            changed=src/key/'corrected'
            entries.append((index,key,raw,changed if changed.exists() else raw))
            if info['kind']=='dent':
                entries.append((index,'spill',changed,src/'spill'))
    rand.shuffle(entries)
    records={}
    folder.mkdir(exist_ok=False,parents=True)
    for k,(index,code,original,candidate) in enumerate(entries):
        order=[original,candidate]
        rand.shuffle(order)
        tag=chr(65+k)
        cols=[root/str(index)/'reference',*order]
        main=plate(cols,['front','west','east'],folder/(tag+'.png'),(30,51,306,285))
        rec=dict(index=index,code=code,trial='L' if order[0]==candidate else 'R',sha=main)
        if code!='spill':
            rec['extra']=plate(cols,['flip_front','right','left','back','zenith','nadir'],
                          folder/(tag+'-more.png'),(30,51,306,285))
        records[tag]=rec
    for i in (0,1):
        c=root/str(i)/'controls'
        plate([c/s for s in ['base','combined','push','smooth']],['front','west','east'],
              folder/('series'+str(i)+'.png'),(30,51,306,285))
    save_json(journal,records)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('run','anonymous','key'):
        p.add_argument(name,type=Path)
    args=p.parse_args()
    prepare(args.run,args.anonymous,args.key)
