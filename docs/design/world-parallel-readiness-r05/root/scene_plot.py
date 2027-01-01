from pathlib import Path
import json,matplotlib.pyplot as plt
import matplotlib.patches as patches
from PIL import Image
P=Path(__file__).resolve().parent;x=json.loads((P/'SCENE-INPUT.json').read_text());actual=json.loads((P/'BLENDER-IMPORT.json').read_text())
fig,ax=plt.subplots(2,2,figsize=(12,9),gridspec_kw={'height_ratios':[1,1.05]})
for i,row in enumerate(x['variants']):
 a=ax[0,i];a.imshow(Image.open(P/(row['variant_id']+'-blender.png')));a.axis('off');a.set_title(row['variant_id']+' | Blender imported 33 parts',fontsize=12)
 a=ax[1,i];bbox=row['room_bbox_xz'];a.add_patch(patches.Rectangle((bbox[0],bbox[1]),bbox[2]-bbox[0],bbox[3]-bbox[1],fill=False,edgecolor='black',lw=2))
 q=actual['rows'][i]
 for r in q['parts']:
  b=r['world_box'];color='#2E6B9E' if 'footrest' in r['id'] else '#90693d'
  a.add_patch(patches.Rectangle((b[0],b[2]),b[3]-b[0],b[5]-b[2],facecolor=color,edgecolor='black',alpha=.5,lw=.5))
 for j,r in enumerate(row['routes']):
  xz=r['path_xz_m'];a.plot([p[0] for p in xz],[p[1] for p in xz],label=r['seat_id'].split(':')[-1],lw=1.5);a.scatter(xz[-1][0],xz[-1][1],s=12)
 a.set(xlim=(bbox[0]-.1,bbox[2]+.1),ylim=(bbox[1]-.1,bbox[3]+.1),aspect='equal',xlabel='world X (m)',ylabel='world Z (m)',title='Frozen room boundary and candidate routes')
 a.legend(loc='upper right',fontsize=8)
fig.suptitle('LIVS R05 | Imported geometry, candidate routes — not a playable or strength-tested scene',fontsize=15)
fig.tight_layout();fig.savefig(P/'scene-preview.jpg',dpi=115,pil_kwargs={'quality':90})
