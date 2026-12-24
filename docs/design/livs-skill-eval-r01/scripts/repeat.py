"""Compare two full independent rebuilds; retain byte hashes separately from image equivalence."""
import sys,json,hashlib
from pathlib import Path as P
from PIL import Image
import numpy as np

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def compare(a,b):
    result={}
    images=[f'public/{n}.png' for n in ('front','right','back','left')]+[f'hidden/{n}.png' for n in ('dawn','dusk','crest')]
    for item in ('s01.blend','mesh.json','s01.glb',*images):
        left,right=a/item,b/item
        lu,ru=digest(left),digest(right)
        line=result[item]={'first_sha256':lu,'second_sha256':ru,'file_match':lu==ru}
        if item.endswith('.png'):
            first,second=(np.array(Image.open(p).convert('RGBA'),dtype='uint8') for p in (left,right))
            assert first.shape==second.shape==(640,640,4)
            line['rgba_sha256']=hashlib.sha256(first.tobytes()).hexdigest()
            line['max_abs_8bit']=int(np.max(abs(first.astype(int)-second.astype(int))))
            line['pixel_mismatch_count']=int(np.any(first!=second,axis=2).sum())
            assert line['max_abs_8bit']==0
        elif item!='s01.blend':
            assert line['file_match']
    for folder in (a,b):
        rec=json.loads((folder/'readback.json').read_text())
        for name in ('blend','mesh'):
            assert rec[name+'_sha256']==digest(folder/('s01.blend' if name=='blend' else 'mesh.json'))
        assert rec['round_trip_key'] and not rec['outside_moved']
        check=json.loads((folder/'exchange.json').read_text())
        assert check['glb']['sha256']==digest(folder/'s01.glb')
        assert check['glb']['oriented_triangle_set_equal']
    return result
if __name__=='__main__':
    print(json.dumps(compare(P(sys.argv[1]),P(sys.argv[2])),indent=2))
