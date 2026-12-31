from pathlib import Path
import numpy as np,subprocess,tempfile
P=Path(__file__).resolve().parent;B=P.parent
f=np.load(P/'N08-geography-design-r02.npz');g=f
with tempfile.TemporaryDirectory() as d:
 d=Path(d)
 for x,n,dt in [(g['territory'],'own.bin','<u2'),(f['z'],'z.bin','<i2'),(f['land'],'land.bin','u1'),(f['sea'],'sea.bin','u1')]:np.asarray(x,dtype=dt).tofile(d/n)
 exe=d/'network';subprocess.run(['g++','-O2','-std=c++17',str(B/'livs-production-logistics-r01/network.cpp'),'-o',str(exe)],check=True)
 # Re-run on adopted design map R02, not actual physical geography.
 subprocess.run([str(exe),str(d),str(P/'8-country-logistics-anchors.txt'),'grade12',str(P/'overlay-grade12')],check=True)
print('8-site overlay network ready')
