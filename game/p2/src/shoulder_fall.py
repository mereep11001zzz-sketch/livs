"""Fit lower temporal lengths against separate shoulder sections. Run once on P2.51d."""
import bpy
from pathlib import Path
import sys, math, random

def smooth(t):
    t=min(1.,max(0.,t))
    return t*t*(3-2*t)

for sex in 'MF':
    obj=bpy.data.objects[sex+'2']
    male=sex=='M'
    head=1.57401 if male else 1.48129
    for i,sp in enumerate(obj.data.splines):
        if i<184:continue
        family,child=divmod(i-184,8)
        lock=random.Random(727+2*2063+family)
        u=abs(((family+.5+lock.uniform(-.20,.20))/67-.5)*2*math.pi)
        if not 1.26<u<1.88:continue
        rank=(child-3.5)/3.5
        tip=sp.points[16].co
        delta=tip.y
        outer=smooth((abs(delta)-.012)/.089)
        # Constrain the central ends above the trapezius and spread the rest
        # in front of and behind the first contact region.
        length=(.042+.018*outer if male else .072+.042*outer)+.004*rank+.004*math.sin(i*5.2)
        shift=tip.z-(head-length)
        for k in range(9,17):
            p=sp.points[k]
            r=(k-8)/8
            p.co.z-=shift*r
            p.co.z-=(.026 if male else .023)*math.sin(math.pi*r)*smooth(r*2)
            p.co.x*=1.+.055*smooth((r-.35)/.65)
            p.co.y-=delta*(.17 if male else .045)*smooth((r-.2)/.8)
            # The outer locks fall past the collar on either side, at
            # varying lengths between the shortest layer and the chest.
            fan=smooth((abs(delta)-.077)/.031)
            if fan:
                p.co.z-=fan*(.090+.014*rank)*smooth((r-.18)/.82)
                p.co.y+=fan*(.046 if delta>0 else -.049)*smooth((r-.14)/.67)
                p.co.x*=1.-.10*fan*smooth((r-.32)/.68)

dest=Path(sys.argv[sys.argv.index('--')+1]).resolve()
assert not dest.exists()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
