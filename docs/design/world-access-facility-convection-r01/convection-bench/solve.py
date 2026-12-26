"""Independent linear Boussinesq benchmark, physical 2-D fields, no forcing.
Period doubled in z for even-u / odd-w,b parity -> free-slip w=0 walls.
Cell-centered collocated centered derivative symbols + projection.
This is not the compressible gas solver.
"""
import numpy as np
G=9.81; CP=1004.; H=2400.; LX=4800.; T0=300.; W0=.6
LAPSES={'stable':.0065,'neutral':G/CP,'unstable':.013}
def buoyancy_frequency(lapse):
    # local dry ideal-gas N²=g/T*(g/cp - Gamma), frozen at midlevel
    return G/(T0-lapse*H/2)*(G/CP-lapse)

def make_grid(nz=24,nx=48,symbol='central'):
    if nz<8 or nx<8 or nz%2 or nx%2: raise ValueError('even grid >=8')
    x=np.arange(nx)*LX/nx
    z=(np.arange(2*nz)+.5)*H/nz
    dx=LX/nx; dz=H/nz
    k=2*np.pi*np.fft.fftfreq(nx,dx)[None,:]
    m=2*np.pi*np.fft.fftfreq(2*nz,dz)[:,None]
    if symbol=='central':
        k=np.sin(k*dx)/dx; m=np.sin(m*dz)/dz
    elif symbol!='spectral': raise ValueError('unknown symbol')
    den=k*k+m*m
    # zero and centered-derivative Nyquist/checkerboard nullspace excluded;
    # initial smooth field has none; linear evolution cannot create modes.
    mask=den>1e-25
    inv=np.zeros_like(den); inv[mask]=1/den[mask]
    return dict(nx=nx,nz=nz,x=x,z=z,k=k,m=m,inv=inv,mask=mask,dx=dx,dz=dz,symbol=symbol)

def project(u,w,Gd):
    uh=np.fft.fft2(u); wh=np.fft.fft2(w)
    k,m,inv=(Gd[q] for q in ('k','m','inv'))
    potential=(k*uh+m*wh)*inv
    uh-=k*potential; wh-=m*potential
    # Nullspace only roundoff in these nonzero-mode benchmarks.
    uh*=Gd['mask']; wh*=Gd['mask']
    return np.fft.ifft2(uh).real,np.fft.ifft2(wh).real

def initial(Gd,mx=1,mz=1,amplitude=W0,initial_b=0.):
    x,z=Gd['x'][None,:],Gd['z'][:,None]
    k=2*np.pi*mx/LX; m=np.pi*mz/H
    w=amplitude*np.sin(m*z)*np.cos(k*x)
    u=-amplitude*m/k*np.cos(m*z)*np.sin(k*x)
    u,w=project(u,w,Gd)
    # same spatial pattern (physical buoyancy acceleration m/s²)
    b=initial_b*np.sin(m*z)*np.cos(k*x)
    return np.stack([u,w,b])

def rhs(y,N2,Gd):
    u,w,b=y
    # Solve incompressible pressure: acceleration = projection of b e_z.
    # No forcing, viscosity, or imposed w trajectory.
    du,dw=project(np.zeros_like(b),b,Gd)
    return np.stack([du,dw,-N2*w])

def rk4(y,dt,N2,Gd):
    if dt<=0 or not np.isfinite(dt) or not np.isfinite(y).all():raise ValueError('invalid state/dt')
    k1=rhs(y,N2,Gd);k2=rhs(y+.5*dt*k1,N2,Gd);k3=rhs(y+.5*dt*k2,N2,Gd);k4=rhs(y+dt*k3,N2,Gd)
    v=y+dt*(k1+2*k2+2*k3+k4)/6
    if not np.isfinite(v).all():raise ValueError('nonfinite')
    return v

def analytics(t,N2,mx=1,mz=1):
    k=2*np.pi*mx/LX;m=np.pi*mz/H; factor=k*k/(k*k+m*m)
    r=np.sqrt(abs(N2)*factor)
    if N2>0:return np.cos(r*t)
    if N2<0:return np.cosh(r*t)
    return np.ones_like(t)

def divergence(y,Gd):
    u,w,b=y
    if Gd['symbol']=='central':
        # independent real-space derivative
        dx,dz=Gd['dx'],Gd['dz']
        return (np.roll(u,-1,1)-np.roll(u,1,1))/(2*dx)+(np.roll(w,-1,0)-np.roll(w,1,0))/(2*dz)
    return np.fft.ifft2(1j*(Gd['k']*np.fft.fft2(u)+Gd['m']*np.fft.fft2(w))).real

def diagnost(y,N2,Gd,w_initial):
    u,w,b=y; nz=Gd['nz']; h=slice(0,nz)
    ke=.5*np.mean(u[h]**2+w[h]**2)
    pe=.5*np.mean(b[h]**2)/N2 if N2!=0 else 0.
    amp=np.sum(w[h]*w_initial[h])/np.sum(w_initial[h]**2)
    parity=max(np.max(abs(u-u[::-1])),np.max(abs(w+w[::-1])),np.max(abs(b+b[::-1])))
    return np.array([amp,np.sqrt(np.mean(w[h]**2)),np.sqrt(np.mean(b[h]**2)),ke,pe,ke+pe,np.max(abs(divergence(y,Gd))),parity])

def run(name,nz=24,nx=48,mx=1,mz=1,until=54.,dt=.5,symbol='central',amplitude=W0):
    N2=buoyancy_frequency(LAPSES[name]); Gd=make_grid(nz,nx,symbol)
    y=initial(Gd,mx,mz,amplitude); y0=y.copy()
    n=int(np.ceil(until/dt));dt=until/n
    seq=[diagnost(y,N2,Gd,y0[1])]
    for _ in range(n):
        y=rk4(y,dt,N2,Gd);seq.append(diagnost(y,N2,Gd,y0[1]))
    times=np.linspace(0,until,n+1)
    return times,np.array(seq),y0,y,Gd
