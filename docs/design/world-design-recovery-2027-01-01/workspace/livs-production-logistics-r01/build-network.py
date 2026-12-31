from pathlib import Path
import numpy as np,csv,json,hashlib,subprocess,tempfile,collections as C
P=Path(__file__).resolve().parent;B=P.parent
def rows(p):return list(csv.DictReader((B/p).open(encoding='utf-8-sig'),delimiter='\t'))
G=rows('livs-history-society-r05/geo-177-crosswalk.tsv');H=rows('livs-history-transmission-r01/259-transmission-chains.tsv')
seats=C.defaultdict(set)
for x in H:seats[x['country_id']].add(int(x['current_seat_reference']))
assert len(seats)==177 and all(len(x)==1 for x in seats.values())
a=B/'livs-modern-geography-r01/Hstrict-exact-geography.npz';b=B/'livs-history-society-r05/geo-source/territory.npz'
with tempfile.TemporaryDirectory() as d:
 d=Path(d);f=np.load(a);g=np.load(b);own=g['territorial_index_candidate'];zz=f['z'];land=f['land'];sea=f['sea']
 assert np.array_equal(land.astype(bool),g['physical_land_candidate'])
 for x,n,dt in [(own,'own.bin','<u2'),(zz,'z.bin','<i2'),(land,'land.bin','u1'),(sea,'sea.bin','u1')]:np.asarray(x,dtype=dt).tofile(d/n)
 (P/'anchors.txt').write_text('\n'.join(f"{x['stable_grid_index']} {x['country_id']} {next(iter(seats[x['country_id']]))}" for x in sorted(G,key=lambda x:x['country_id']))+'\n')
 exe=d/'network';subprocess.run(['g++','-O2','-std=c++17',str(P/'network.cpp'),'-o',str(exe)],check=True)
 for cap in ('grade06','grade12'):
  subprocess.run([str(exe),str(d),str(P/'anchors.txt'),cap,str(P/cap)],check=True)
print('network generated')
