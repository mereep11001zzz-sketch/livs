"""Plot measured Blender truth and independent decoded GLB triangles, no illustration substituted."""
from pathlib import Path
import json,csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import verify as v
P=Path(__file__).resolve().parent
fig=plt.figure(figsize=(12,14));fig.subplots_adjust(left=.05,right=.95,bottom=.05,top=.88,hspace=.30,wspace=.12)
for i,c in enumerate(['A','B','H']):
 t=json.loads((P/'fixtures'/c/'source-truth.json').read_text());j,b=v.load(P/'fixtures'/c/'asset.glb')
 truth=[];tc=[];actual=[];ac=[]
 for n in t['nodes'].values():
  for q in n.get('triangles',[]):
   truth.append(v.points(np.array(q['world']),v.C))
   tc.append(np.array(t['materials'][q['material']]['baseColorFactor'])[:3]**.45)
 def visit(k,M):
  node=j['nodes'][k];W=M@v.matrix(node)
  if 'mesh' in node:
   for pr in j['meshes'][node['mesh']]['primitives']:
    p=v.read_accessor(j,b,pr['attributes']['POSITION']);idx=v.read_accessor(j,b,pr['indices']).reshape(-1,3)
    material=j['materials'][pr['material']]['pbrMetallicRoughness']['baseColorFactor']
    for tri in idx:actual.append(v.points(p[tri],W));ac.append(np.array(material)[:3]**.45)
  for ch in node.get('children',[]):visit(ch,W)
 for k in j['scenes'][j.get('scene',0)]['nodes']:visit(k,np.eye(4))
 a=np.array(truth);mid=(a.max(axis=(0,1))+a.min(axis=(0,1)))/2;span=max(a.max(axis=(0,1))-a.min(axis=(0,1)))*.57
 for z,(tri,col,label) in enumerate([(truth,tc,'Blender source'),(actual,ac,'Independent GLB decode')]):
  ax=fig.add_subplot(3,2,i*2+z+1,projection='3d');ax.add_collection3d(Poly3DCollection(tri,facecolors=col,edgecolors='#263238',linewidths=.3,alpha=.97))
  ax.set(xlim=(mid[0]-span,mid[0]+span),ylim=(mid[1]-span,mid[1]+span),zlim=(mid[2]-span,mid[2]+span),xlabel='X (m)',ylabel='Y up (m)',zlabel='Z (m)',title=f'{c}: {label} · {len(tri)} triangles')
  ax.set_box_aspect([1,1,1]);ax.view_init(elev=22,azim=-62,vertical_axis='y');ax.tick_params(labelsize=8);ax.xaxis.label.set_size(8);ax.yaxis.label.set_size(8);ax.zaxis.label.set_size(8);ax.set_title(ax.get_title(),fontsize=10,pad=10)
fig.suptitle('WORLD140 M25 · original geometry and independent decoded GLB\nRestricted static asset contract R1 — actual triangle plots, not engine rendering',fontsize=14)
fig.savefig(P/'WORLD140-M25-geometry.png',dpi=145)
