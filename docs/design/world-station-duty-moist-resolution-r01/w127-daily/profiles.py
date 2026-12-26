"""Candidate access scenario, not actual accessibility certification.
Old synthetic WALK edges with <=12% remain valid for ordinary profile; step-free
slope<=5% is a sensitivity screen only, because actual width/surface etc unknown.
Candidate added edges require geometry and profile pass. No bus/road mode changes.
"""
from collections import defaultdict
from math import ceil
def permitted(e,profile,sc):
    if 'walk' not in e['modes']:return False
    cls=e.get('access_class','old_walk')
    if cls=='old_walk':return abs(e.get('grade',0))<=((.05 if profile=='stepfree' else .12)+1e-9)
    if cls=='lift':
        return sc.get('lifts',False) and not sc.get('lift_outage',False) and e.get('geometry_pass',False) and (profile=='ordinary' or e.get('stepfree_pass',False))
    if cls=='stairs':return profile=='ordinary' and sc.get('stairs',False) and e.get('geometry_pass',False)
    if cls=='ramp':return sc.get('ramps',False) and e.get('geometry_pass',False) and (profile=='ordinary' or e.get('stepfree_pass',False))
    if cls in ['bridge','path']:return sc.get('paths',False) and e.get('geometry_pass',False) and (profile=='ordinary' or e.get('stepfree_pass',False))
    return False
def profile_routes(nodes,edges,profile,sc):
    g=defaultdict(list)
    for e in edges:
        assert e['a'] in nodes and e['b'] in nodes and e['a']!=e['b']
        if not permitted(e,profile,sc):continue
        kmh=e.get('kmh',4) if profile=='ordinary' else min(3,e.get('kmh',4))
        if e.get('access_class')=='lift':
            # Path score includes half-direction headway; actual movement uses scheduled service.
            duration=max(1,e['lift_travel_ticks']+ceil(e['lift_direction_headway_ticks']/2))
        else:duration=max(1,ceil(3600*e['length_km']/(kmh*sc['speed']*5)))
        g[e['a']].append((e['b'],duration,e['id']))
        if not e.get('one_way',False):g[e['b']].append((e['a'],duration,e['id']))
    return g
