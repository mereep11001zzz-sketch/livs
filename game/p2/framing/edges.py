"""Read the warm silhouette in original screenshots at the default release camera.
Use the same 884 x 648 scene crop on both revisions. No image writes."""
import csv,json,sys,hashlib
from pathlib import Path
import numpy as np
from PIL import Image

def edges(pixels):
 rgb=pixels[:,:884].astype(float)
 y,x=np.where((rgb[:,:,0]-rgb[:,:,2]>18)&(rgb[:,:,0]>55))
 assert len(y)>1000
 return x.min(),y.min(),883-x.max(),647-y.max(),int((y==0).sum())

def collect(suite,out):
 count=0
 with out.open('w',newline='') as f:
  w=csv.writer(f)
  w.writerow('actor frame phase left top right bottom row0 jpg_sha256'.split())
  for r in map(json.loads,(suite/'run.jsonl').read_bytes().splitlines()):
   if r['event']!='frame' or not r['stage'].endswith('release'):continue
   k=r['config']['selected']
   a=r['models'][k]
   assert r['config']['view']==8 and r['grip'] in [3,4]
   p=suite/f"{r['n']:04d}.jpg"
   with Image.open(p) as im:
    assert im.size==(1152,648)
    w.writerow([a['sex']+str(a['lod']),r['n'],r['grip'],*edges(np.array(im)),hashlib.sha256(p.read_bytes()).hexdigest()])
   count+=1
 assert count==120,count
if __name__=='__main__':collect(*map(Path,sys.argv[1:]))
