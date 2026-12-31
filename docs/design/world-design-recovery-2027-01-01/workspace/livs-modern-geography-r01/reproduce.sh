#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p terrain-base
cat patch/F0 patch/F1 > patch/F-from-D.npz
python reconstruct.py
python patch/recover-routes.py "$(realpath terrain-base)" "$(realpath patch/route.cpp)" Hstrict
python - <<'PY'
import hashlib,json,numpy as np
from pathlib import Path
p=Path('terrain-base');q=json.load(open('patch/Hstrict-review.json'))['route_hashes']['Hstrict'];a={k:hashlib.sha256((p/('Hstrict-'+k+'.bin')).read_bytes()).hexdigest() for k in q};assert a==q
L=np.fromfile(p/'Hstrict-land.bin','u1').reshape(1500,3000).astype(bool);s=np.fromfile(p/'Hstrict-sea.bin','u1').reshape(1500,3000).astype(bool);w=np.load('../livs-history-society-r05/geo-source/territory.npz')['physical_land_candidate'];o=np.load('../livs-history-society-r05/geo-source/combined-land-topology.npz')['largest_ocean_4near'];assert (L==w).all() and (s==o).all()
json.dump({'route_hashes_exact':a,'source_expected':q,'W108_land_and_sea_exact':True,'actual_water_supply_verified':False},open('recovery-verification.json','w'),indent=2)
PY
python build.py
g++ -std=c++17 -O3 sea-routes.cpp -o sea-routes
g++ -std=c++17 -O3 land-routes.cpp -o land-routes
./sea-routes terrain-base/D-sea.bin terrain-base/Hstrict-z.bin sea-pairs.txt sea-route-comparison.tsv sea-paths.tsv
./land-routes terrain-base/D-land.bin terrain-base/Hstrict-z.bin land-pairs.txt land-route-comparison.tsv land-paths.tsv
python verify.py
python domestic.py
python revisit.py
python draw.py
