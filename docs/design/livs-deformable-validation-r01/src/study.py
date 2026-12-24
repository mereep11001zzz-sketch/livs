"""Reproducible C++ input deck and isolated, paired trials on Blender rest data."""
import csv, json, hashlib, subprocess as sp, sys, os, shutil, gzip
from pathlib import Path as P
import numpy as np

SRC=P(__file__).resolve().parent
FLAGS=['-std=c++17','-O3','-ffp-contract=off','-Wall','-Wextra','-pedantic','-Werror']
def digest(b): return hashlib.sha256(b).hexdigest()
def writecsv(p,rows):
    if not rows:raise ValueError('empty table')
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def sha(p):return digest(p.read_bytes())
def translate(frames,scale):
    """Same exact linear rest segments at subdivision. For cloth also use nested coarsening."""
    if scale==1:return frames
    if scale==.5:return frames[:,[0,1,*range(2,frames.shape[1],2)]] if len(frames)==4 else frames[::2,::2]
    a=frames
    for axis in ([1] if len(frames)==4 else [1,0]):
        a=a.swapaxes(0,axis)
        r=np.empty((2*len(a)-1,*a.shape[1:]))
        r[::2]=a
        r[1::2]=(a[1:]+a[:-1])*.5
        a=r.swapaxes(0,axis)
    return a

def shape(p,c,kind,scale,diameter_factor=1.):
    info=json.loads(c.read_text())
    assert info['up']=='+Z' and info['length_unit']=='m' and info['revision']==1
    sphere=info['support']
    v=np.array(info['rest'])
    if kind=='hair':
        v=v.reshape(4,info['samples'],2,3).mean(2)
        assert [a['id'] for a in info['roots']]==[101,102,103,104]
        assert np.allclose(v,[r['rest'] for r in info['roots']],rtol=0,atol=3e-8)
        assert info['pins']==[i*info['samples']*2+j for i in range(4) for j in range(4)]
        density=5.7e-6*diameter_factor**2
        margin=.00075
    else:
        cols,rows=info['grid']
        assert info['pins']==list(range(cols))
        v=v.reshape(rows,cols,3)
        density,margin=.18,.002
    v=translate(v,scale)
    ny,nx=v.shape[:2]
    lines=[]
    for y,row in enumerate(v):
        for x,xyz in enumerate(row):
            identity=(info['roots'][y]['id']*1000+x) if kind=='hair' else y*nx+x
            # Root and first tangent held on the reference and refined fibers.
            pin=(x<=max(1,int(scale)) if kind=='hair' else y==0)
            lines.append(' '.join(map(str,[identity,int(pin),*xyz])))
    payload='\n'.join(lines)+'\n'
    head=[nx,ny,*sphere['center'],sphere['r'],margin,density]
    signature=digest((sha(c)+str(head)+payload).encode())
    p.write_text(' '.join(map(str,['LIVS1',kind,signature,*head]))+'\n'+payload)
    return nx,ny,v

def keys(kind,label):
    # All streams share t=0..0.5. Cubic smoothstep external controls, no free point keys.
    a=np.array([[0,0,0,0],[.50,0,0,0],[.70,1,.28,0],[.90,1,1,.5],
                [1.04,.55,1,1],[1.20,-.5,-.67,1],[1.38,-.5,-.67,-.35],
                [1.58,0,0,0],[2,0,0,0]],float)
    if label=='still':a[:,1:]=0
    if label in ('no_pose','no_wind','no_motion'):a[:,{'no_pose':1,'no_wind':2,'no_motion':3}[label]]=0
    if label=='reverse':a[:,2]*=-1
    if kind=='hair':
        axes=[[.064,0,0],[2.1,.22,0],[-.028,.005,.022]]
    else:
        axes=[[.055,.006,.028],[1.7,2.1,.65],[.042,-.027,.026]]
    return np.column_stack([a[:,0],*[a[:,idx+1:idx+2]*r for idx,r in enumerate(axes)]])
def put_keys(p,a):
    p.write_text(str(len(a))+'\n'+'\n'.join(' '.join(map(str,row)) for row in a)+'\n')
def config(kind,label):
    # Cloth directions in N/m and B in N m. Guide EA in N and EI in N m^2.
    k=[960,16,165.,490.,42.,.00011,.36,2.15,1] if kind=='cloth' else [960,16,9.,1.,1.,2.3e-7,.25,2.9,1]
    if label=='dt60':k[0]=60
    if label=='dt120':k[0]=120
    if label=='dt240':k[0]=240
    if label=='dt480':k[0]=480
    if label=='iter4':k[1]=4
    if label=='iter32':k[1]=32
    if label=='frictionless':k[6]=0
    if label=='pass_through':k[8]=0
    if label=='bend_soft':k[5]/=8
    if label=='bend_hard':k[5]*=8
    if label=='grain90':k[2],k[3]=k[3],k[2]
    if label=='weak_shear':k[4]/=10
    if label=='thick':
        k[2]*=1.4**2
        k[5]*=1.4**4
    return k
def pack(p):
    return gzip.compress(p.read_bytes(),compresslevel=9,mtime=0)
def load_frames(path,nx,ny):return np.fromfile(path,dtype='<f8').reshape(-1,ny,nx,6)
def run(contract,folder,quick=False,kinds=('cloth','hair')):
    folder.mkdir(parents=True)
    for sub in ['native','raw','native/input','native/states','native/traces']:(folder/sub).mkdir()
    dest=folder/'native'
    deck=dest/'input'
    exe=folder/'xpbd'
    log=(dest/'run.log').open('w')
    def note(msg):
        msg=msg.rstrip()
        print(msg,file=log,flush=True)
        print(msg,flush=True)
    def call(args,expect=0,reason=''):
        out=sp.run(list(map(str,args)),capture_output=True,text=True)
        clean=' '.join(map(str,args)).replace(str(folder)+'/','').replace(str(SRC)+'/','src/')
        note(f'$ {clean}\nexit={out.returncode}  {(out.stdout+out.stderr).strip()}')
        if out.returncode!=expect or reason not in out.stderr:raise RuntimeError('Unexpected result: '+clean)
    call(['g++',*FLAGS,SRC/'xpbd.cpp','-o',exe])
    summaries=[];branches=[];variants=[];restarts=[]
    for kind in kinds:
        c=contract/('pin.json' if kind=='cloth' else 'hair.json')
        dims={}
        for scale,tag in [(1,'base'),(.5,'coarse'),(2,'fine')]:
            p=deck/f'{kind}_{tag}.shape'
            dims[tag]=shape(p,c,kind,scale)
        if kind=='hair':dims['thick']=shape(deck/'hair_thick.shape',c,kind,1.,1.4)
        paths={}
        for driver in ['drive','still','no_pose','no_wind','no_motion','reverse']:
            path=deck/f'{kind}_{driver}.keys'
            put_keys(path,keys(kind,driver))
            paths[driver]=path
        labels=['base','repeat','resume','still','no_pose','no_wind','no_motion','reverse','frictionless','pass_through',
                'dt60','dt120','dt240','dt480','iter4','iter32','coarse','fine','bend_soft','bend_hard']
        if kind=='cloth':labels+=['grain90','weak_shear']
        else:labels+=['thick']
        if quick:labels=['base','resume','still','no_wind','pass_through','dt60','dt480','fine']
        runs={}
        for label in labels:
            name=kind+'_'+label
            size=label if label in dims else 'base'
            inp=deck/f'{kind}_{size}.shape'
            nx,ny,rest=dims[size]
            opts=config(kind,label)
            driver=label if label in paths else 'drive'
            params=deck/f'{kind}_{label if opts!=config(kind,"base") else "base"}.cfg'
            if not params.exists():params.write_text(' '.join(map(str,opts))+'\n')
            d=folder/'raw'/name
            args=[exe,inp,params,paths[driver],d]
            # Input interventions begin from the identical, already moving solver state.
            statefile=None
            if label=='resume':statefile='moving.txt'
            if driver!='drive':statefile='fork.txt'
            if statefile:args.append(runs['base']['d']/statefile)
            call(args)
            tr=np.genfromtxt(d/'trace.csv',delimiter=',',names=True)
            frames=load_frames(d/'frames.f64',nx,ny)
            if not np.isfinite(frames).all() or not np.isfinite(tr.view('<f8')).all():raise ValueError('nonfinite')
            start=75 if statefile=='moving.txt' else 30 if statefile else 0
            assert len(frames)==121-start and len(tr)==round(opts[0]*(2-start/60))+(not start)
            if label=='base':
                assert tr['pin_m'].max()<1e-8 and tr['intrusion_m'].max()<1e-8 and tr['projections'].sum()>0
            if label=='pass_through':
                assert tr['intrusion_m'].max()>.001 and tr['projections'].sum()==0
            if label in ['repeat','resume']:
                ref=runs['base']
                assert frames.tobytes()==ref['f'][start:].tobytes()
                assert sha(d/'end.txt')==sha(ref['d']/'end.txt')
                restarts.append(dict(kind=kind,test=label,start_s=start/60,identical_samples=len(frames),identical_state=True,sha_end=sha(d/'end.txt'),sha_interval=digest(frames.tobytes())))
                continue
            if driver!='drive':
                a=runs['base']['f'][start:]
                assert frames[0].tobytes()==a[0].tobytes()
                delta=np.linalg.norm(frames[:,:,:,0:3]-a[:,:,:,0:3],axis=-1)
                free=delta[:,:,2:] if kind=='hair' else delta[:,1:,:]
                choice=np.unravel_index(free.argmax(),free.shape)
                assert free.max()>1.e-5
                branches.append(dict(kind=kind,intervention=label,shared_s=.5,initial_error_m=float(delta[0].max()),max_free_delta_mm=round(1000*free.max(),6),peak_s=round((start+choice[0])/60,6),end_free_delta_mm=round(1000*free[-1].max(),6)))
            runs[label]=dict(f=frames,d=d,nx=nx,ny=ny,trace=tr)
            (dest/'traces'/f'{name}.csv.gz').write_bytes(pack(d/'trace.csv'))
            if label=='base':
                for state in ('fork','moving','end'):shutil.copyfile(d/f'{state}.txt',dest/'states'/f'{kind}_{state}.txt')
            times=tr[tr['step']>0]
            cpu=times['cpu_us']
            wall=times['wall_us']
            summary=dict(kind=kind,trial=label,hz=opts[0],iterations=opts[1],nx=nx,ny=ny,n=nx*ny,start_s=start/60,
                 samples=len(times),max_stretch_pct=100*tr['stretch'].max(),max_compression_pct=100*tr['compression'].max(),
                 weft_pct=100*tr['weft'].max(),warp_pct=100*tr['warp'].max(),shear_pct=100*tr['shear'].max(),
                 bend_mm=1000*tr['bend_m'].max(),residual_mm=1000*tr['residual_m'].max(),max_pin_mm=1000*tr['pin_m'].max(),
                 min_gap_mm=1000*tr['gap_m'].min(),deficit_mm=1000*tr['margin_deficit_m'].max(),intrusion_mm=1000*tr['intrusion_m'].max(),
                 contact_steps=int((tr['projections']>0).sum()),peak_speed_m_s=tr['vmax_m_s'].max(),
                 energy_end_J=tr['kinetic_J'][-1],finite=1,cpu_p50_us=np.median(cpu),cpu_p95_us=np.percentile(cpu,95),
                 wall_p95_us=np.percentile(wall,95),cpu_total_ms=cpu.sum()/1000,
                 trajectory_sha=sha(d/'frames.f64'),settings=params.name,input=paths[driver].name,shape=inp.name)
            summaries.append({k:round(float(v),10) if isinstance(v,(np.floating,float)) else v for k,v in summary.items()})
        for label,val in runs.items():
            if label in paths or label=='base':continue
            a,b=runs['base']['f'][...,:3],val['f'][...,:3]
            if label in ('coarse','fine'):
                def sub(v):return (v[:,:,[0,1,*range(2,v.shape[2],2)]] if label=='coarse' else v[:,:,::2]) if kind=='hair' else v[:,::2,::2]
                if label=='coarse':a=sub(a)
                else:b=sub(b)
            e=np.linalg.norm(a-b,axis=-1)
            variants.append(dict(kind=kind,trial=label,common_points=e.shape[1]*e.shape[2],rms_mm=round(1000*np.mean(e**2)**.5,6),peak_mm=round(1000*e.max(),6),end_rms_mm=round(1000*np.mean(e[-1]**2)**.5,6)))
        inp=deck/f'{kind}_base.shape'
        params=deck/f'{kind}_base.cfg'
        nx0,ny0,src=dims['base']
        mid=src[ny0//2,nx0//2]
        bad=keys(kind,'drive')
        center=np.array(list(map(float,inp.read_text().splitlines()[0].split()[5:8])))
        bad[0,-3:]=mid-center
        put_keys(deck/f'{kind}_overlap.keys',bad)
        call([exe,inp,params,deck/f'{kind}_overlap.keys',folder/'reject'],2,'initial contact')
        corrupt=(runs['base']['d']/'moving.txt').read_text().splitlines()
        (folder/'truncated.txt').write_text('\n'.join(corrupt[:-1]))
        call([exe,inp,params,paths['drive'],folder/'reject',folder/'truncated.txt'],2,'state node')
        call([exe,deck/f'{kind}_fine.shape',params,paths['drive'],folder/'reject',runs['base']['d']/'moving.txt'],2,'state contract')
    for name,rows in [('trials',summaries),('branches',branches),('sensitivity',variants),('restart',restarts)]:writecsv(dest/(name+'.csv'),rows)
    log.close()
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('contract',type=P)
    parser.add_argument('folder',type=P)
    parser.add_argument('--kind',choices=['cloth','hair'])
    parser.add_argument('--quick',action='store_true')
    opt=parser.parse_args()
    run(opt.contract.resolve(),opt.folder.resolve(),opt.quick,[opt.kind] if opt.kind else ('cloth','hair'))
