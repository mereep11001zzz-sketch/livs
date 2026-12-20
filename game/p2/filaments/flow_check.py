"""Diagnostic images only. Values are displayed RGB bytes, not vector coordinates."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

folder=Path(sys.argv[1])
for i in range(1,4):
    for name in ['basis','strand']:
        with Image.open(folder/f'{name}-{i}.png') as im:
            r,g,b=np.asarray(im.convert('RGB')).transpose(2,0,1)[:,62:628,8:876]
        x=b[(r<10)&(g>240)]
        print(i,name,len(x),np.percentile(x,[5,50,95]))
        if name=='basis':
            basis=x
        elif not (len(x)==len(basis)>10000 and np.median(x)>np.median(basis)+100):
            raise ValueError('check diagnostic images')
