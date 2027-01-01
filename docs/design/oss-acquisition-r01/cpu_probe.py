"""Small CPU synthetic tests through acquired package entrypoints; not product acceptance."""
from pathlib import Path
import json, math, importlib.metadata, sqlite3
import numpy as np
from scipy import integrate, sparse
import trimesh, networkx as nx, shapely, simpy, xarray as xr, pint, meshio
from skfem import MeshTri, Basis, ElementTriP1, asm
from skfem.models.poisson import laplace
out=[]
def ck(name,ok,observed):
 out.append({'name':name,'pass':bool(ok),'observed':observed})
 assert ok,name
# numerical conservation/analytic integration
v,e=integrate.quad(lambda x:x*x,0,1);ck('SciPy analytic integral',abs(v-1/3)<1e-12,v)
m=np.array([[1.,2.],[3.,4.]]);ck('NumPy matrix',np.array_equal(m@m,np.array([[7,10],[15,22]])),(m@m).tolist())
B=Basis(MeshTri().refined(2),ElementTriP1());a=asm(laplace,B);err=float(np.max(np.abs(a@np.ones(a.shape[0]))));ck('scikit-fem constant nullspace',err<1e-12,err)
# geometry/navigation/finite supply synthetic
b=trimesh.creation.box(extents=[1,2,3]);ck('trimesh box volume',abs(b.volume-6)<1e-12,b.volume)
p=shapely.box(0,0,1,1);q=shapely.box(.5,.5,1.5,1.5);ck('Shapely overlap',abs(p.intersection(q).area-.25)<1e-12,p.intersection(q).area)
g=nx.DiGraph();g.add_weighted_edges_from([('A','B',2),('B','C',3),('A','C',9)]);ck('NetworkX directed route',nx.shortest_path_length(g,'A','C',weight='weight')==5,nx.shortest_path(g,'A','C',weight='weight'))
u=pint.UnitRegistry();val=(3*u.meter).to('centimeter').magnitude;ck('Pint units',val==300,val)
data=xr.DataArray([2,3,4],dims=['time']);ck('xarray temporal sum',int(data.sum())==9,int(data.sum()))
env=simpy.Environment();stock=simpy.Container(env,capacity=4,init=4);evt=stock.get(3);env.run(until=evt);ck('SimPy finite supply',stock.level==1,stock.level)
# meshio array integrity no file data from outside
m=meshio.Mesh([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]],[('triangle',[[0,1,2]])]);ck('meshio triangle',len(m.cells_dict['triangle'])==1,m.cells_dict['triangle'].tolist())
# existing sqlite authority exercise
con=sqlite3.connect(':memory:');con.execute('create table q(id int primary key,n int check(n>=0))');con.execute('insert into q values(1,2)');failure=False
try:con.execute('update q set n=-1')
except sqlite3.IntegrityError:failure=True
ck('SQLite prevents negative stock',failure and con.execute('select n from q').fetchone()[0]==2,con.execute('select n from q').fetchone()[0])
vers={x:importlib.metadata.version(x) for x in ['numpy','scipy','trimesh','scikit-fem','networkx','pint','shapely','simpy','xarray','meshio']}
p=Path(__file__).resolve().parent/'evidence'/'CPU-PACKAGE-PROBE.json';p.write_text(json.dumps({'versions':vers,'checks':out,'passed':len(out),'actual_gpu':False,'production_authorization':False},indent=2)+'\n');print('CPU packages',len(out),'pass',vers)
