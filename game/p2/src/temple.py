"""Comb existing adult guides over the temporal region. Blender units in metres."""
import bpy, math, random, sys
from pathlib import Path
from math import sin,cos,pi
from mathutils import Vector

def ease(x):
    x=max(0.,min(1.,x))
    return x*x*(3-2*x)

def comb(obj,eye,style):
    coil=style==3
    sign_eye=1 if obj.name.startswith('M') else 0
    for i,sp in enumerate(obj.data.splines):
        if i<184:continue
        family,child=divmod(i-184,8)
        lock=random.Random(727+style*2063+family)
        u=((family+.5+lock.uniform(-.20,.20))/67-.5)*2*pi
        a=abs(u)
        if a<.90 or a>2.27:continue
        side=1 if u>0 else -1
        rank=(child-3.5)/3.5
        phase=lock.uniform(-pi,pi)+rank*.13
        # The middle families overlap the front and back falls, with
        # staggered ends above the trapezius, instead of splitting at the ear.
        layer=1.26<a<1.88
        t=(a-1.26)/.62
        end=.107+.018*sign_eye+.017*sin(phase)+.011*rank+.035*(2*t-1)**2
        if coil:end+=.005
        for k,p in enumerate(sp.points):
            if k<3:continue
            q=p.co.xyz
            depth=eye-q.z
            if layer:
                r=(k-8)/8
                depth=-.039+(end+.039)*r if k>=8 else min(depth,-.039-.016*(8-k))
                bend=ease((k-2)/4)
                v=(abs(family-33)-13.55)/7.05+.114*rank
                angle=phase+(8.7 if coil else 4.)*r
                amp=(.012 if coil else .005)*ease((k-4)/5)
                x=.136+.005*sign_eye+.006*rank+.004*cos(phase)+amp*sin(angle)-.010*(2*v-1)**2
                y=-.078+.177*v+amp*cos(angle)+.008*sin(r*4)
                if k<8:
                    x-=.0024*(8-k)**2
                    y=y*(.85+.15*bend)-.002*(8-k)
                x=max(x,.133+.006*sign_eye+.004*rank-.0018*max(0,8-k)**2-.013*ease((abs(y)-.029)/.038)-.016*ease((depth-.054)/.057))
                if k<8:depth=min(depth,-.039-.020*(8-k))
                q=q.lerp(Vector((side*x,y,eye-depth)),bend)
                if k<7:
                    q.y+=(y-q.y)*ease((k-2)/1.7)
                    q.z+=.010*sin(pi*(k-2)/5)
                if k>10:
                    q.y+=.031*(2*t-1)*ease((k-10)/6)
            elif coil and a<1.27:
                # Balance the suspended front arc without moving the roots.
                w=ease((depth+.056)/.135)
                y=-.085-.055*ease((depth-.105)/.125)+.013*cos(phase+11*(k-8)/8)+.010*rank
                q.y+=(y-q.y)*w
                q.x+=(side*(.124+.015*sin(phase+11*(k-8)/8)+.009*rank)-q.x)*w*.62
            elif coil and a>=1.88:
                w=ease((depth+.016)/.161)
                q.y-=(.011 if sign_eye else .015)*w
                q.x*=1.-.095*w
            else:continue
            p.co=(*q,1)
        if layer:
            for _ in range(3):
                knots=[p.co.xyz for p in sp.points]
                for k in range(3,8):
                    q=knots[k].lerp((knots[k-1]+knots[k+1])*.5,.53)
                    sp.points[k].co=(*q,1)
for sex in 'MF':
    for style in (2,3):
        obj=bpy.data.objects[sex+str(style)]
        eye=(.84 if sex=='M' else 0.)-obj.location.z
        print(obj.name,eye)
        comb(obj,eye,style)
destination=Path(sys.argv[sys.argv.index('--')+1]).resolve()
assert not destination.exists()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(destination),compress=True)
