"""Editable continuous loft in millimetres. The shape is wholly synthetic."""
from math import cos,sin,radians,pi,tau,exp
from pathlib import Path as P
import json
import hashlib

R=P(__file__).resolve().parents[1]/'judge/form/recipe.json'

def spline(control,i,t):
    a=control[max(0,i-1)]
    b=control[i]
    c=control[i+1]
    d=control[min(i+2,len(control)-1)]
    y=[]
    for k in range(6):
        # Zero tangents on both sides of the flat foot, without overshooting below z=0.
        v=.5*(c[k]-a[k])
        w=.5*(d[k]-b[k])
        if k==0:
            if i<=1:
                v=0
            if i==0 or i+1==len(control)-1:
                w=0
        y.append(b[k]+t*v+t*t*(3*(c[k]-b[k])-2*v-w)+t**3*(2*(b[k]-c[k])+v+w))
    return y

def bell(x):
    return (1-x*x)**3 if abs(x)<1 else 0.

def mesh(recipe):
    cfg=recipe['samples']
    n=cfg['around']
    body=recipe['profile']
    f=recipe['fluting']
    q=recipe['depression']
    steps=cfg['between_rows']
    rings=(len(body)-1)*steps-1
    verts=[(*body[0][1:3],body[0][0])]
    final=verts.copy()
    faces=[]
    affected=[]
    for layer in range(1,rings+1):
        i,t=divmod(layer,steps)
        z,cx,cy,rx,ry,roll=spline(body,i,t/steps)
        a=radians(roll)
        weight=bell((z-53)/55)
        assert rx>0 and ry>0 and z>=verts[-1][2]
        for j in range(n):
            theta=tau*j/n
            u=theta+f['phase']+f['twist_rad_per_mm']*(z-53)
            groove=exp(-10*(1+cos(f['lobes']*u)))
            rad=1+weight*(f['amplitude']*cos(f['lobes']*u)-f['groove']*groove)
            x=rx*rad*cos(theta)
            y=ry*rad*sin(theta)
            xx=x*cos(a)-y*sin(a)
            yy=x*sin(a)+y*cos(a)
            base=(cx+xx,cy+yy,z)
            dz=z-q['z_mm']
            dt=(theta-q['theta_rad']-q['tilt_rad_per_mm']*dz+pi)%tau-pi
            delta=q['depth_mm']*bell(dz/q['radius_z_mm'])*bell(dt/q['radius_theta_rad'])
            scale=1-delta/(xx*xx+yy*yy)**.5
            assert scale>0.35
            verts.append(base)
            final.append((cx+scale*xx,cy+scale*yy,z))
            if delta>0:
                affected.append(len(final)-1)
    top=len(final)
    final.append((*body[-1][1:3],body[-1][0]))
    verts.append(final[-1])
    for j in range(n):
        k=(j+1)%n
        faces.extend([(0,k+1,j+1),(top-n+j,top-n+k,top)])
    for m in range(rings-1):
        for j in range(n):
            a=1+m*n+j
            b=1+m*n+(j+1)%n
            faces.extend([(a,b,b+n),(a,b+n,a+n)])
    return verts,final,faces,affected

def generate():
    recipe=json.loads(R.read_text())
    return mesh(recipe)
