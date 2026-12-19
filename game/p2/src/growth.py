"""Whole-figure nonclinical growth study. A featureless neutral mannequin.
Different landmark intervals, cranial vault and jaw profile, no uniform shrink."""
import bpy,numpy as np
from pathlib import Path
root=Path(__file__).resolve().parents[1]
for o in list(bpy.context.scene.objects):
 if o.name not in ['SkinM','Drive.M']:bpy.data.objects.remove(o,do_unlink=True)
o=bpy.data.objects['SkinM']
o.shape_key_clear()
arm=bpy.data.objects['Drive.M']
src=[0,.093,.52,.945,1.06,1.27,1.435,1.54,1.67232,1.81516]
dst=[0,.056,.331,.58,.672,.812,.93,1.006,1.102,1.24]
def transform(v):
 x,y,z=v
 a=abs(x)
 zz=np.interp(z,src,dst)
 # Independent head, face, thorax, pelvic girdle and limb cross sections.
 sx=np.interp(z,[0,.15,.40,.71,.94,1.08,1.25,1.44,1.53,1.62,1.73,1.82],[.76,.7,.69,.69,.68,.73,.68,.62,.76,.89,.94,.94])
 sy=np.interp(z,[0,.13,.5,.95,1.07,1.28,1.44,1.53,1.63,1.74],[.71,.78,.72,.65,.76,.60,.64,.72,.85,.90])
 if a>.21:
  zz+=np.clip((a-.21)/.1,0,1)*np.clip((1.38-z)/.61,0,1)*.065
 # neutral continuous pelvic shell and rounded abdominal profile
 if .795<z<1.125 and y<0 and a<.14:
  k=np.clip(1-(a/.14)**2,0,1)*np.exp(-((z-.936)/.095)**2)
  y=y*(1-k)-.094*k
 if z>1.54 and y<0:
  y+=.012*np.exp(-((z-1.62)/.043)**2)*np.exp(-(x/.03)**2)
 return (sx*x,sy*y,zz)
for v in o.data.vertices:v.co=transform(v.co[:])
o.data.update()
o.location.x=0;arm.location.x=0
bpy.context.view_layer.objects.active=arm
bpy.ops.object.mode_set(mode='EDIT')
for b in arm.data.edit_bones:
 b.head=transform(b.head[:]);b.tail=transform(b.tail[:])
bpy.ops.object.mode_set(mode='OBJECT')
arm['eye']=transform(arm['eye'][:]);arm['crown']=transform(arm['crown'][:])
arm['stations']=dst
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'master'/'Growth.blend'),compress=True)
