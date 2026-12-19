"""Build editable metric fields in a copy of the P2.19 masters. Units: mm."""
from pathlib import Path
import bpy,numpy as np,json,sys

def step(q,lo,hi):
 t=np.clip((q-lo)/(hi-lo),0.,1.)
 return t*t*(3.-2.*t)

def unit(v):return v/np.linalg.norm(v)

class Blueprint:
 def __init__(self,s):
  self.s=s
  self.arm=bpy.data.objects['Drive.'+s]
  p=self.points={b.name:np.array(b.head_local)*1000 for b in self.arm.data.bones}
  # Values are sculpt targets for these individual cages. The axial columns
  # are ankle, knee, hip, spine, ribs, neck base and head pivot displacements.
  self.axial={
   'HeadHeight':[0,0,0,0,0,-14,-14],
   'NeckLength':[0,0,0,0,0,-12,0],
   'ThoraxLength':[0,0,0,0,-18,0,0],
   'TrunkLength':[0,-11,-22,-22,0,0,0],
   'PelvicHeight':[0,-6,-12,0,0,0,0],
   'Femur':[0,-34,0,0,0,0,0],
   'Shin':[0,22,22,22,0,0,0]}
  self.levels=np.array([p[n][2] for n in ['FootL','ShinL','ThighL','Spine','Ribs','Neck','Head']])
  male=s=='M'
  self.upper=25. if male else 20.
  self.lower=22. if male else 18.
  self.shoulder=31. if male else 26.
  self.pelvis=18. if male else 17.
  self.elbow=p['ForeL']
  self.wrist=p['HandL']
  self.shoulder_point=p['ArmL']
  self.upper_axis=unit(self.elbow-self.shoulder_point)
  self.fore_axis=unit(self.wrist-self.elbow)
 def deltas(self):
  result={}
  def set_delta(field,name,v):
   if np.linalg.norm(v)<1.e-7:return
   result.setdefault(field,{})[name]=[float(v[0]*.001),float(v[2]*.001),float(-v[1]*.001)]
  for name in self.points:
   for f,offsets in self.axial.items():
    i={'Root':2,'Spine':3,'Ribs':4,'Neck':5,'Head':6,'Mandible':6}.get(name,5)
    if name.startswith('Foot'):i=0
    if name.startswith('Shin'):i=1
    if name.startswith('Thigh'):i=2
    set_delta(f,name,np.array([0,0,offsets[i]]))
   if not name.endswith(('L','R')):continue
   d=1 if name.endswith('L') else -1
   if name.startswith(('Arm','Fore','Hand','Digit','Tip')):
    set_delta('Shoulders',name,[self.shoulder*d,0,0])
    if not name.startswith('Arm'):
     set_delta('UpperArm',name,self.upper*self.upper_axis*[d,1,1])
    if not name.startswith(('Arm','Fore')):
     set_delta('Forearm',name,self.lower*self.fore_axis*[d,1,1])
   if name.startswith(('Thigh','Shin','Foot')):
    set_delta('Pelvis',name,[self.pelvis*d,0,0])
  return result
 def fields(self,v):
  x,y,z=v.T;a=abs(x);sign=np.sign(x)
  pos=v.copy();pos[:,0]=a
  d=np.column_stack([sign,np.ones_like(x),np.ones_like(x)])
  A,K,H,P,R,N,B=self.levels
  E=self.elbow;W=self.wrist;S=self.shoulder_point
  mask=step(a,np.interp(z,[W[2],E[2],S[2]],[205,160 if self.s=='M' else 140,85]),
                 np.interp(z,[W[2],E[2],S[2]],[254,224 if self.s=='M' else 193,S[0]]))
  mask*=step(z,S[2]+96,S[2]+22)
  arm=step(a,80 if self.s=='M' else 86,S[0]-(33 if self.s=='M' else 0))*step(z,S[2]+95,S[2]+15)
  arm*=step(z,W[2]-240,W[2]-145)+step(z,W[2]-145,W[2]-240)*step(a,189,236)
  arm=arm*step(z,E[2]-105,E[2]+100)+mask*step(z,E[2]+100,E[2]-105)
  edits={}
  def add(name,q):edits[name]=q
  zero=x*0
  def delta(x=zero,y=zero,z=zero):return np.column_stack([x,y,z])
  # Smooth longitudinal reparameterisation. The shoulder girdle and both
  # arms follow the base of the neck; the face keeps its local offsets.
  for f,offsets in self.axial.items():
   levels=self.levels.copy()
   levels[5]=S[2]+8
   levels[6]=B-42
   dz=np.interp(z,levels,offsets)
   dz=dz*(1-mask)+mask*offsets[5]
   add(f,delta(z=dz))
  def along(p,q,amount):
   slope=unit(q-p)
   t=(pos-p)@slope/np.linalg.norm(q-p)
   return d*slope*(amount*mask*step(t,.06,.93))[:,None]
  add('UpperArm',along(S,E,self.upper))
  add('Forearm',along(E,W,self.lower))
  add('Shoulders',delta(sign*arm*self.shoulder))
  # Both legs translate with their hip. Keep the medial skin separate
  # instead of letting the left and right inner thighs cross.
  pelvic=step(z,P+95,H+30)*(1-mask)
  width=step(a,0,np.interp(z,[K,H],[20,85]))*pelvic
  add('Pelvis',delta(sign*self.pelvis*width))
  add('PelvisDepth',delta(y=y*.14*step(z,H-170,H-45)*step(z,P+105,H+62)*(1-mask)))
  def cuff(p,axis,extent,rad,amp):
   rel=pos-p
   t=rel@axis
   cross=rel-t[:,None]*axis
   radial=step(np.linalg.norm(cross,axis=1),rad*1.4,rad)
   z0,z1,z2,z3=extent
   factor=step(t,z0,z1)*step(t,z3,z2)*radial*amp
   return d*cross*factor[:,None]
  add('Wrist',cuff(W,self.fore_axis,(-96,-42,-20,15),57,.135))
  add('Ankle',cuff(self.points['FootL'],unit(self.points['FootL']-self.points['ShinL']),(-115,-40,-3,47),64,.15))
  return edits
 def sculpt(self,o):
  v=np.array([q.co[:] for q in o.data.vertices])*1000
  if not o.data.shape_keys:o.shape_key_add(name='Basis')
  for name,q in self.fields(v).items():
   if not np.any(abs(q)>.001):continue
   k=o.shape_key_add(name=name,from_mix=False)
   k.slider_min=-1.
   k.data.foreach_set('co',((v+q)*.001).astype('f').ravel())
 def author(self):
  self.arm['segment_offsets']=json.dumps(self.deltas(),separators=(',',':'))
  for n in ['Skin','Muscle','Structure','Support']:
   o=bpy.data.objects.get(n+self.s)
   if o:self.sculpt(o)
if __name__=='__main__':
 dest=Path(sys.argv[-1]).resolve()
 assert not dest.exists()
 for s in 'MF':Blueprint(s).author()
 bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
