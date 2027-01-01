from pathlib import Path
import json,matplotlib.pyplot as plt,numpy as np
from PIL import Image
P=Path(__file__).resolve().parent;R=P.parents[1]/'parallel-r05';x=json.loads((P/'NATIVE-FIXTURE-RESULTS.json').read_text())
f,ax=plt.subplots(2,2,figsize=(11.5,7.2))
for i,r in enumerate(x['rows']):
 a=ax[0,i];a.imshow(Image.open(R/'root'/(r['variant']+'-blender.png')));a.axis('off');a.set_title(r['variant']+' | R05 Blender')
 a=ax[1,i];a.imshow(Image.open(P/r['render_file']));a.axis('off');a.set_title('R06 native software-render adapter\n33 imported parts, 396 triangles; no play')
f.suptitle('LIVS | Frozen furniture geometry — same source GLB, different renderer',fontsize=15)
f.tight_layout();f.savefig(P/'native-comparison.jpg',dpi=115,pil_kwargs={'quality':91})
