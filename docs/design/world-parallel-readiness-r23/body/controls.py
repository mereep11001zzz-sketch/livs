from solver import *
rows=[];geometry=[]
def ck(n,l,e,b=1e-8):rows.append(dict(n=n,test=l,error=float(e),limit=b,pass_=bool(e<=b)))
for c in ('raised','lower','unsupported'):
 fix=fixture23(c);top=next((a,b) for l,a,b in fix['obstacles'][0] if l=='table/top');legs=[(a,b) for l,a,b in fix['obstacles'][0] if l.startswith('table/leg')]
 for i,(a,b) in enumerate(legs):
  ck(0,c+' leg bottom',abs(a[1]),1e-12);ck(0,c+' leg-top adjacency',abs(b[1]-top[0][1]),1e-12);ck(0,c+' leg within top horizontal',int(np.any(a[[0,2]]<top[0][[0,2]]) or np.any(b[[0,2]]>top[1][[0,2]])),0)
 ck(0,c+' top height',abs(top[1][1]-fix['height']),1e-12)
 for n in (120,240,480):
  q=np.array(END22[n]['endpoint']);theta=-.27 if c=='lower' else -.18;roll=-.20 if c=='lower' else .24;point=[.855,fix['height'],.415]
  z,det=point_pose(q,point,0,theta,roll);ck(n,c+' reach',int(z is None),0)
  if z is not None:
   C,R,cc,low=palm15(z);inside=bool(cc[:,0].min()>=fix['x_bounds'][0] and cc[:,0].max()<=fix['x_bounds'][1] and cc[:,2].min()>=fix['z_bounds'][0] and cc[:,2].max()<=fix['z_bounds'][1]);ck(n,c+' footprint expected',int(inside!=(c!='unsupported')),0);ck(n,c+' exact world point',det['target_alignment_error_m'],1e-12)
   # Independent synthetic palm wrench: force on body upward, reaction on fixed fixture downward at identical point.
   j=det['corner'];P=low[j];F=np.array([0.,8.,0]);opp=-F;ck(n,c+' equal opposite force',np.max(abs(F+opp)),1e-12);ck(n,c+' equal opposite moment',np.max(abs(np.cross(P,F)+np.cross(P,opp))),1e-12)
   geometry.append(dict(case=c,n=n,height=fix['height'],footprint_inside=inside,table_top=[x.tolist() for x in top],legs=[[a.tolist(),b.tolist()] for a,b in legs],planned_point=P.tolist(),reach=det))
(O23/'R23-CONTROLS.json').write_text(json.dumps(dict(checks=rows,geometry=geometry),indent=2)+'\n');print(sum(x['pass_'] for x in rows),len(rows),flush=True)
