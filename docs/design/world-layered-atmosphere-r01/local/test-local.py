import numpy as np,sys,json
from pathlib import Path
from local_model import build_local_fields,EXCHANGE_CAP,COOLING_CAP_C
from local_model import _geometry
O=Path(sys.argv[1]);O.mkdir(exist_ok=True,parents=True)
records=[]
def record(name,ok,details=None):
 assert bool(ok),name;records.append({'name':name,'passed':True,'details':details})
H,W=20,40;ch,cw=4,8;fac=5;R=20.
def calc(z,l,o,u,v,tl=28.,ts=20.,R=R):
 a=l.reshape(ch,fac,cw,fac).mean((1,3));b=o.reshape(ch,fac,cw,fac).mean((1,3));h=np.where(l,z,0).reshape(ch,fac,cw,fac).mean((1,3))/np.maximum(a,1e-12)
 def full(f):return np.broadcast_to(f,(ch,cw)).copy().astype(float)
 frozen=[x.copy() for x in (z,l,a,b,h)]
 r=build_local_fields(z,l,a,b,h,full(tl),full(ts),full(u),full(v),R)
 assert all(np.array_equal(x,y) for x,y in zip(frozen,(z,l,a,b,h)))
 return r
l=np.ones((H,W),bool);o=np.zeros_like(l)
z=np.full((H,W),100.0)
a=calc(z,l,o,5.,0.)
record('uniform inland flat terrain: all local terms zero',all(np.array_equal(v,np.zeros((ch,cw))) for v in a.values()))
# Fine ridge at last native cell of a coarse block: east wind climbs from west, west wind reverses.
ridge=z.copy();ridge[:,9]+=800
e=calc(ridge,l,o,5.,0.)
w=calc(ridge,l,o,-5.,0.)
record('east upwind extra lift in west ridge block',np.all(e['lift'][:,1]>0),float(e['lift'][1,1]))
record('east lee extra in neighboring eastern block',np.all(e['lee'][:,2]>0),float(e['lee'][1,2]))
record('west wind reverses upslope and lee spatially',np.all(w['lee'][:,1]>0)&np.all(w['lee'][:,2]==0)&np.all(w['lift'][:,1]>0),[float(w['lee'][1,1]),float(w['lee'][1,2])])
record('same fine ridge without movement: no exchange',all(np.all(x==0) for x in calc(ridge,l,o,0.,0.).values()))
# Mirror invariance in longitude, and reverse corresponding east wind.
mirror=calc(ridge[:,::-1].copy(),l[:,::-1].copy(),o[:,::-1].copy(),-5.,0.)
record('mirror geometry with east/west wind reversal',all(np.allclose(e[k][:,::-1],mirror[k],atol=1e-15,rtol=0) for k in e))
# Linear native slope on the middle of a large land transect: no unresolved interior slope.
linear=np.tile(np.arange(W,dtype=float)*10+1,(H,1))
a=calc(linear,l,o,5.,0.)
record('linear terrain coarse slope exactly accounted in interior',np.all(a['lift'][:,1:6]<1e-14)&np.all(a['lee'][:,1:6]<1e-14))
# Native ocean strip and lowland, first upwind event cooling test; synthetic sphere scaled to ~native spacing.
sea=np.zeros((H,W),bool);sea[:,:5]=True;land=~sea
zs=np.where(land,30.,-3000.)
e=calc(zs,land,sea,5.,0.)
w=calc(zs,land,sea,-5.,0.)
record('cool coastal lowland only for approaching marine air at west shore',np.all(e['cooling'][1:3,1]<0)&np.all(w['cooling'][1:3,1]==0),[float(e['cooling'][1,1]),float(w['cooling'][1,1])])
# Rotate the sea strip across the longitude seam by one complete coarse block.
# East wind now approaches first land block via cyclic west sea; west wind must not take short arc against wind.
sr=np.roll(sea,-5,axis=1);lr=~sr;zr=np.roll(zs,-5,axis=1)
er=calc(zr,lr,sr,5.,0.);wr=calc(zr,lr,sr,-5.,0.)
record('periodic longitude seam rotation: east fields covariant',all(np.allclose(np.roll(e[k],-1,axis=1),er[k],atol=1e-14,rtol=0) for k in e))
record('periodic longitude seam rotation: west fields covariant',all(np.allclose(np.roll(w[k],-1,axis=1),wr[k],atol=1e-14,rtol=0) for k in w))
record('actual marine cooling across seam only onshore central latitudes',np.all(er['cooling'][1:3,0]<0)&np.all(wr['cooling'][1:3,0]==0),[float(er['cooling'][1,0]),float(wr['cooling'][1,0])])
same=calc(zs,land,sea,5.,0.,tl=20.,ts=20.)
record('no sea-air cooling if temperatures equal',np.all(same['cooling']==0))
warm=calc(zs,land,sea,5.,0.,tl=20.,ts=30.)
record('warm sea never triggers artificial cooling',np.all(warm['cooling']==0))
bar=zs.copy();bar[:,5]=500.
blocked=calc(bar,land,sea,5.,0.)
record('coastal highland blocks shallow marine rays behind it',np.all(blocked['cooling'][1:3,1]==0),float(blocked['cooling'][1,1]))
record('zero coastal wind no artificial correction',np.all(calc(zs,land,sea,0.,0.)['cooling']==0))
# Existing unknown inland water with no ocean cannot serve as marine source.
wet=np.ones((H,W),bool);wet[8:10,8:10]=False
water=np.where(wet,20.,-32768.);nothing=calc(water,wet,np.zeros_like(wet),5.,0.)
record('no open ocean means no marine cooling even if inland water',np.all(nothing['cooling']==0))
# Bathymetry not used for slope/cooling.
other=zs.copy();other[sea]=-50
b=calc(other,land,sea,5.,0.)
record('native bathymetry change leaves local terms invariant',all(np.array_equal(e[k],b[k]) for k in e))
# Bounds and no water cells; strong wind synthetic intentionally extreme.
v=calc(ridge,l,o,10000.,-10000.)
record('finite bounded exchange/cooling for strong wind',all(np.isfinite(x).all() for x in v.values()) and v['lift'].max()<=EXCHANGE_CAP and v['lee'].max()<=EXCHANGE_CAP and v['cooling'].min()>=-COOLING_CAP_C)
record('pure ocean block outputs zero',all(np.all(v[:,0]==0) for v in e.values()))
record('input-array invariance',True,'Every case compared frozen pre/post native and coarse arrays')
(O/'synthetic-validation.json').write_text(json.dumps({'tests':records,'all_pass':all(r['passed'] for r in records)},indent=2)+'\n')
print(json.dumps(records,indent=2))
