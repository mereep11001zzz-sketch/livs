#!/usr/bin/env python3
"""Rerun pinned WORLD52 routing once on local terrain candidate. Keep outputs separate."""
import json
from pathlib import Path
P=Path(__file__).resolve().parent;D=P.parent;Q=P/'routed';Q.mkdir(exist_ok=True)
original=(D/'world-watersheds-r01/build-watersheds.py').read_text().split('# Global map:')[0]
source=original.replace("E=D/'world-elevation-r01'","E=P.parent").replace("=='95440513468b98adff1e760bd03559bb6891e94e68645fde585afb4a484df131'","")
assert source!=original and "E=P.parent" in source
exec(compile(source,'WORLD60-reroute','exec'),{'__file__':str(Q/'reroute.py'),'__name__':'__main__'})
print('candidate routing saved')
