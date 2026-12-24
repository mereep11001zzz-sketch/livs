"""Support sections in mm. Rays advance to the first triangle of the visible body.
A unit row tangential coordinate u, fixed coordinate v, depth toward the viewer.
All frames are world-space orthonormal. F01 CP7 and CP8 have identical topology.
"""
import numpy as np

class Lines:
    def __init__(self,p,t,mask):
        self.ids = np.flatnonzero(mask[t].all(axis=1))
        self.t=t[self.ids]
        self.p=p
        self.proj=None

    def frame(self,axis=(1.,0.,0.),normal=(0.,1.,0.),v=None):
        u=np.asarray(axis,dtype=float); u/=np.linalg.norm(u)
        w=np.asarray(normal,dtype=float); w/=np.linalg.norm(w)
        assert abs(u@w)<1.e-6
        if v is None: v=np.cross(u,w)
        self.uvw=np.array([u,v,w])
        self.proj=self.p[self.t]@self.uvw.T
        self.vmin=self.proj[:,:,1].min(axis=1)
        self.vmax=self.proj[:,:,1].max(axis=1)
        return self

    def pick(self,v,samples):
        if self.proj is None:self.frame()
        ids=np.flatnonzero((self.vmin<=v)&(v<self.vmax))
        projected=self.proj[ids]
        a,b=np.nonzero((projected[:,:,1]<=v)!=(projected[:,[1,2,0],1]<=v))
        e=projected[a,b]
        f=projected[a,(b+1)%3]
        t=(v-e[:,1])/(f[:,1]-e[:,1])
        segments=(e+t[:,None]*(f-e)).reshape(-1,2,3)
        s0=segments[:,0];s1=segments[:,1]
        u0=np.minimum(s0[:,0],s1[:,0])
        u1=np.maximum(s0[:,0],s1[:,0])
        xx=np.array(samples)
        k,l=np.nonzero((xx>=u0[:,None])&(xx<u1[:,None]))
        h=(xx[l]-s0[k,0])/(s1[k,0]-s0[k,0])
        yy=s0[k,2]+h*(s1[k,2]-s0[k,2])
        dep=np.full(len(samples),-np.inf)
        np.maximum.at(dep,l,yy)
        idx=np.full(len(samples),-1,dtype=int)
        top=dep[l]==yy
        idx[l[top]]=self.ids[ids[k[top]]]
        dep[idx<0]=np.nan
        return dep,idx

def frames(side):
    A,U,Z=(side,0.,0.),(0.,1.,0.),(0.,0.,1.)
    B=(0.,-1.,0.)
    arch=((.60*side,-.80,0.),(.80*side,.60,0.),Z,(56.*side,110.,0.))
    return dict(F=(Z,U,A),B=(Z,B,A),W=(Z,A,U),P=(A,Z,U),O=arch)


# Label, mesh, stored pose, frame, fixed columns, scan interval, pitch (mm).
CUTS=[
    ('H02.lower','Body',1,'F',[23.,35.,48.],1548.,1568.,.5),
    ('H02.upper','Body',1,'F',[23.,35.,48.],1591.,1607.,.5),
    ('H02.temple','Body',1,'O',[1564.,1570.,1577.,1582.,1588.,1594.],-3.,19.,.5),
    ('H03.buccal','Body',1,'F',[25.,32.,44.],1512.,1552.,.5),
    ('H05.oral','Body',1,'F',[16.,24.,30.],1491.,1524.,.5),
    ('H05.jaw','Body',1,'W',[44.,59.,81.],1491.,1519.,.5),
    ('U01.crest','Body',1,'P',[-18.,0.,10.,18.,31.],90.,170.,1.),
    ('U01.deltoid','Body',1,'F',[136.,146.,157.,165.],1235.,1340.,1.),
    ('U01.axilla','Body',2,'F',[153.,165.,182.,209.],1242.,1328.,1.),
    ('U02.elbow','Body',1,'F',[184.,192.,204.],1014.,1178.,1.),
    ('U03.forearm','Body',1,'B',[210.,217.,227.],930.,1057.,1.),
    ('U03.carpus','Body',1,'W',[43.,54.,63.],810.,893.,1.),
    ('T02.waist','Body',1,'F',[74.,96.],970.,1090.,1.),
    ('T03.ilium','Body',1,'B',[84.,107.],893.,1050.,1.),
    ('L01.thigh','Body',1,'F',[65.,89.,113.],571.,864.,1.),
    ('L01.patella','Body',1,'F',[80.,92.,100.],470.,575.,1.),
    ('L01.hamstring','Body',1,'B',[71.,94.,114.],450.,630.,1.),
    ('L02.tibia','Body',1,'F',[101.,115.,127.],211.,460.,1.),
    ('L02.calf','Body',1,'B',[101.,115.,127.],211.,460.,1.),
    ('L02.heel','Body',1,'B',[114.,126.,138.],25.,167.,1.),
    ('C01.strap','Bra',1,'P',[-18.,0.,10.,18.],62.,126.,1.),
    ('C01.underband','Bra',2,'F',[55.,85.,110.],1155.,1215.,1.),
    ('C01.waistband','Briefs',1,'F',[54.,84.,114.],940.,1027.,1.),
]


def project(p,t,spec,cols,u):
    # Cut a generous prism around the sample columns. All native triangle
    # spans must fit the margin, so an intervening triangle cannot be culled.
    axis,n,v=spec[:3]
    org=np.array(spec[3] if len(spec)==4 else [0.,0.,0.])
    r=p@axis-org@axis
    s=p@v-org@v
    k=(r>u[0]-22)&(r<u[-1]+22)&(s>min(cols)-22)&(s<max(cols)+22)
    sampler=Lines(p,t,k).frame(axis,n,v)
    for col in cols:
        z,idx=sampler.pick(col+org@v,u+org@axis)
        yield z-org@n,idx


def value(x):
    return f'{x:.7f}' if np.isfinite(x) else ''


def profile(folder,before,after):
    import csv
    raw=open(folder/'support-sections.csv','w',newline='')
    summary=open(folder/'support-turns.csv','w',newline='')
    samples=csv.writer(raw,lineterminator='\n')
    turns=csv.writer(summary,lineterminator='\n')
    key=['region','object','pose','side','frame','column_mm']
    samples.writerow(key+['sample_mm','depth_before_mm','depth_after_mm','tri_before','tri_after','comparable'])
    turns.writerow(key+['pairs','stations_5mm','mean_delta_mm','min_delta_mm','max_delta_mm',
                        'min_at_mm','max_at_mm','peak_turn_before_deg','peak_turn_after_deg',
                        'peak_at_before_mm','peak_at_after_mm'])
    for current in (before,after):
        for name in ('Body','Bra','Briefs'):
            t=current[name+'_T']
            for suffix in ('','_A'):
                p=current[name+suffix]
                for j in range(3):
                    if np.linalg.norm(p[t[:,j]]-p[t[:,j-1]],axis=1).max()>=22.:
                        raise ValueError('Extend the section search margin')
    for signed,side in ((1,'R'),(-1,'L')):
        table=frames(signed)
        for region,name,pose,frame,cols,start,stop,pitch in CUTS:
            item=name+('' if pose==1 else '_A')
            u=np.arange(start,stop+.01,pitch)
            probe=lambda mesh:project(mesh[item],mesh[name+'_T'],table[frame],cols,u)
            step=int(round(5./pitch))
            for y,(a,i),(b,j) in zip(cols,probe(before),probe(after)):
                label=[region,name,pose,side,frame,y]
                valid=np.isfinite(a)&np.isfinite(b)
                # An eye opening can expose the back of its socket. A
                # garment opening can expose the opposite edge of the same
                # cloth. Keep all raw hits. For tangents restrict both hits
                # to the same physical layer, independently of the change.
                depth_floor={'H02.temple':-15.,'C01.strap':1308.,
                             'C01.underband':0.,'C01.waistband':0.}
                if region in depth_floor:
                    valid&=(a>depth_floor[region])&(b>depth_floor[region])
                for t,z0,z1,ta,tb,match in zip(u,a,b,i,j,valid):
                    samples.writerow(label+[t,value(z0),value(z1),ta,tb,int(match)])
                use=np.flatnonzero(valid)
                if not len(use):
                    raise ValueError(('Empty station',label))
                bins=np.flatnonzero(np.convolve(valid.astype(int),np.ones(2*step+1,int),'valid')==2*step+1)+step
                def peak(z):
                    if len(bins)==0:return ('','')
                    angle=np.degrees(np.arctan((z[step:]-z[:-step])/5.))
                    change=np.abs(angle[bins]-angle[bins-step])
                    k=change.argmax()
                    return value(change[k]),u[bins[k]]
                change=b[use]-a[use]
                pa,xa=peak(a)
                pb,xb=peak(b)
                turns.writerow(label+[len(use),len(bins),value(change.mean()),value(change.min()),value(change.max()),
                                      u[use[change.argmin()]],u[use[change.argmax()]],pa,pb,xa,xb])
    raw.close()
    summary.close()


if __name__=='__main__':
    from pathlib import Path
    import argparse
    from replay8 import load
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    folder=parser.parse_args().folder
    profile(folder,*load(folder))
