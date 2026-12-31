"""R06 physical screening: two grey radiative air layers, implicit spherical diffusion,
finite mixed water/salt/ice enthalpy, separate lake state, finite ocean deep heat.
Not a GCM or an adopted climate. World seconds, no forced regional temperature."""
from pathlib import Path
import numpy as np, sys,json,time
from scipy.linalg import solve_banded
from transport import Transport,M0,C0
from atmosphere import longwave,vertical,condense,saturation,PRESSURES,HEIGHTS
P=Path(__file__).resolve().parent;B=P.parent
R=1250000.; SIG=5.670374419e-8; LV=2.5e6; LF=334000.; CP=3990.; CI=2100.; rho=1025.; KI=2.2
S0=1361.; tilt=np.radians(23.4); DL=86400.; MONTHS=np.array([31,28,31,30,31,30,31,31,30,31,30,31]); md=np.repeat(np.arange(12),MONTHS)
geo=B/'livs-minashiro-south-r02/N08-geography-design-r02.npz'
def phase(E,M,S):
    # Water mass includes dissolved salt; salt retained in liquid, ice fresh.
    # T freezing approximation = -54 S/ml C. Liquid and ice equilibrium enthalpy,
    # below freshwater complete freeze use sensible ice capacity.
    M=np.maximum(M,1e-30); sm=np.maximum(S,0); tf0=-54*sm/M; e0=CP*M*tf0
    bb=E+LF*M+54*sm*(CP-CI); disc=np.sqrt(bb*bb+4*LF*54*sm*CI*M)
    ml=np.where(bb>=0,(bb+disc)/(2*LF),np.divide(108*sm*CI*M,disc-bb,out=np.zeros_like(bb),where=disc-bb>0))
    ml=np.clip(ml,0,M); ml=np.where(E>=e0,M,ml); mi=M-ml
    T=np.where(E>=e0,E/(CP*M),np.where(sm>0,-54*sm/np.maximum(ml,1e-30),np.where(ml>0,0,(E+LF*M)/(CI*M))))
    return T,mi,ml,1000*sm/np.maximum(ml,1e-30)
def rad(T):
    x=np.maximum(T+273.15,0); x=x*x;return SIG*x*x
def qsat(T):
    # Tetens saturation, effective column integral ~14% surface saturation mixing ratio times column mass.
    es=611.2*np.exp(np.clip(17.67*T/(T+243.5),-20,8))
    return 1500*.622*es/np.maximum(101325-es,5000)
def avg(a):return float(np.mean(a))
class Grid:
 def __init__(self,H,W,step):
    self.H=H;self.W=W;self.dt=step; f=np.load(geo)
    L=f['land']; S=f['sea']; z=f['z'].astype(float); n=1500//H; assert n*H==1500 and n*W==3000
    def agg(a):return a.reshape(H,n,W,n).mean((1,3))
    self.l=agg(L);self.s=agg(S);self.k=1-self.l-self.s;self.k=np.maximum(self.k,0)
    self.z=agg(np.where(L,z,0))/np.maximum(self.l,1e-30)
    self.depth=agg(np.where(S,np.maximum(-z,1.),0))/np.maximum(self.s,1e-30)
    self.lat=np.arcsin(1-2*(np.arange(H)+.5)/H);self.lon=(np.arange(W)+.5)*2*np.pi/W-np.pi
    self.edges=np.arcsin(np.clip(1-2*np.arange(H+1)/H,-1,1));self.area=4*np.pi*R**2/(H*W)
    # volume/heat diffusion: K m2/s * face length / center distance / cell area.
    self.cy=2*np.pi*R*np.cos(self.edges[1:-1])/W/(R*np.diff(-self.lat))/self.area
    self.cx=R*np.diff(-self.edges)/(R*np.cos(self.lat)*2*np.pi/W)/self.area
    self.ewlen=R*np.cos(self.lat)*2*np.pi/W;self.nslen=R*np.diff(-self.edges)
    self.f=2*2*np.pi/DL*np.sin(self.lat)[:,None]
    self.bands={}
 def diffusion(self,x,K):
    # positive implicit Euler in longitude then latitude. Exact telescoping flux balance to roundoff.
    if K==0:return x
    if K not in self.bands:
     c=self.cy*K*self.dt; l=np.r_[0,c];r=np.r_[c,0]
     band=np.zeros((3,self.H));band[1]=1+l+r; band[0,1:]=-c;band[2,:-1]=-c
     eigen=1+2*(self.cx*K*self.dt)[:,None]*(1-np.cos(2*np.pi*np.arange(self.W//2+1)/self.W))
     self.bands[K]=(band,eigen)
    band,eigen=self.bands[K]
    x=np.fft.irfft(np.fft.rfft(x,axis=1)/eigen,n=self.W,axis=1)
    return solve_banded((1,1),band,x,check_finite=False)
 def sun(self,d):
    decl=np.arcsin(np.sin(tilt)*np.sin(2*np.pi*(d-79)/365));lat=self.lat[:,None];h=np.arccos(np.clip(-np.tan(lat)*np.tan(decl),-1,1))
    return np.maximum(0,S0/np.pi*(h*np.sin(lat)*np.sin(decl)+np.cos(lat)*np.cos(decl)*np.sin(h)))
 def gradients(self,x):
    east=(np.roll(x,-1,1)-np.roll(x,1,1))/(2*self.ewlen[:,None])
    north=(np.vstack([x[:1],x[:-1]])-np.vstack([x[1:],x[-1:]]))/(np.r_[self.nslen[0],self.nslen[:-1]]+self.nslen)[:,None]
    return east,north
 def pressure_wind(self,T):
    # diagnostic hydrostatic thermal pressure closure; actual dry-air mass pressure isn't integrated.
    # Drag-Coriolis equilibrium r u - f v = -p_x/rho_air, r v + f u = -p_y/rho_air.
    p=101325-90*(T-T.mean(axis=1,keepdims=True))
    px,py=self.gradients(p);r=1/18000.;f=self.f;a=-px/1.2;b=-py/1.2
    u=(r*a+f*b)/(r*r+f*f);v=(r*b-f*a)/(r*r+f*f)
    err=max(float(np.max(abs(r*u-f*v-a))),float(np.max(abs(r*v+f*u-b))))
    return p,u,v,err
 def ocean_pairs(self,temp,m,salt,E,dt,waterfrac,kind):
    # Same mass swapped each direction. Exchange liquid enthalpy/salt, ice not advected.
    # Metric diffusion coefficient K=80 m2/s ocean; lake no inter-cell exchange (lakes not connected by coarse adjacency).
    if kind=='lake':return E,salt
    for axis,coeff in ((1,self.cx[:,None]),(0,np.r_[self.cy,0][:,None])):
     # conservative simultaneous transfer cap ensures total donor fraction <= 0.2 per axis
     mn=np.roll(m,-1,axis=axis); wn=np.roll(waterfrac,-1,axis=axis)
     share=np.minimum(m,mn)*np.minimum(.10,80*dt*coeff)*np.where((waterfrac>.05)&(wn>.05),1,0)
     if axis==0:share[-1]=0
     c=salt/np.maximum(m,1e-30); ce=CP*temp
     ds=share*(c-np.roll(c,-1,axis=axis));dh=share*(ce-np.roll(ce,-1,axis=axis))
     salt+=np.roll(ds,1,axis=axis)-ds;E+=np.roll(dh,1,axis=axis)-dh
    return E,salt
def run(label,H=15,years=1,nsub=4,init='warm',K=160000.,eps2=.82,dtmax=60.,days=365,enabled=True,mixing=True,radmode='band'):
  W=2*H;dt=DL/nsub;g=Grid(H,W,dt); l,s,k=g.l,g.s,g.k; z=g.z; lat=g.lat[:,None]
  transport=Transport(g,enabled,mixing); lmask=l>1e-10;smask=s>1e-10;kmask=k>1e-10
  CL=7e6; C1=C0; C2=4.0e6; C3=2.2e6; CD=CP*rho*150
  lapse=.006*g.z*l; t0=25-42*np.sin(lat)**2; t0=np.broadcast_to(t0,(H,W)).copy()
  if init=='cold':t0-=12
  elif init=='hot':t0+=10
  A1=C1*(t0-lapse-7); A2=C2*(t0-lapse-30); A3=C3*(t0-lapse-55)
  landE=l*CL*(t0-.006*z); soil=l*80.;snow=l*0.; q=.6*saturation(A1/C1,PRESSURES[0],M0);q2=.6*saturation(A2/C2,PRESSURES[1],4000.);q3=.6*saturation(A3/C3,PRESSURES[2],2200.)
  # Actual finite water/salt ledger, ice state initially derived from enthalpy but no pre-imposed negative liquid energy.
  ms=s*rho*25.; ss=ms*.035; mk=k*1000*10.; sk=k*0.
  Tso=np.maximum(-1.89,t0);Tlk=np.maximum(0,t0-.006*z)
  Es=CP*ms*Tso; Ek=CP*mk*Tlk; Ed=s*CD*(3+7*np.cos(lat)**2)
  runoffstock=0.;total_runoff=0.; total_energy=(avg(A1+A2+A3+landE+Es+Ek+Ed+LV*(q+q2+q3)-LF*snow)+transport.mechanical()); initial_water=avg(ms+mk+soil+snow+q+q2+q3); initial_salt=avg(ss+sk); energy_ext=0.
  def reservoirs():
    return {k:avg(v) for k,v in [('low_sensible',A1),('mid_sensible',A2),('top_sensible',A3),('vapor_latent',LV*(q+q2+q3)),('land_sensible',landE),('snow_latent',-LF*snow),('sea_enthalpy',Es),('lake_enthalpy',Ek),('deep_heat',Ed)]}|{'mechanical':transport.mechanical()}
  init_res=reservoirs()
  fields=['air_C','air_upper_C','land_C','sea_C','lake_C','ice_m','lake_ice_m','rain_land_mm_grid','runoff_mm_grid','ET_land_mm_grid','snow_mm_grid','soil_mm_grid','rain_water_mm_grid','evap_water_mm_grid','SWabs','OLR','salinity_psu','pressure_u_mps','pressure_v_mps','cloud_proxy','air_top_C','vapor_low_kgm2','vapor_mid_kgm2','vapor_top_kgm2','LWdown','conv_swap_kgm2','condens_low_mm_grid','condens_mid_mm_grid','condens_top_mm_grid']
  acc=np.zeros((12,len(fields),H,W)); yearly=[]; prev=None; maxE=maxW=maxSalt=maxWind=0.; minimum_water=1e30; maxS=0.;maxI=0.; tstart=time.monotonic()
  for yr in range(years):
    yrdata=np.zeros((len(fields),H,W)); year_ext=0.;meltDays=0.;grossMelt=0.;grossFreeze=0.
    for d in range(days):
      sol=g.sun(d+.5)
      for sub in range(nsub):
        oldE=(avg(A1+A2+A3+landE+Es+Ek+Ed+LV*(q+q2+q3)-LF*snow)+transport.mechanical());oldW=avg(ms+mk+soil+snow+q+q2+q3)+runoffstock
        A1,q,Es,ms,ss,Ed=transport.step(A1,q,Es,ms,ss,Ed,dt,phase,dtmax); C1=C0*transport.m/M0
        T1=A1/C1;T2=A2/C2;T3=A3/C3;Tl=np.divide(landE,l*CL,out=T1.copy(),where=lmask);Ts,Is,ls,sal=phase(Es,ms,ss);Tk,Ik,lk,salk=phase(Ek,mk,sk)
        # phase values on absent cells masked; finite-water brine and freshwater phase check
        sal=np.where(smask,sal,0); Ts=np.where(smask,Ts,T1);Tk=np.where(kmask,Tk,T1)
        hs=np.divide(Is,s*917,out=np.zeros_like(Is),where=smask);hk=np.divide(Ik,k*917,out=np.zeros_like(Ik),where=kmask)
        masses=[transport.m,4000.,2200.]
        rh=np.stack([np.clip(qq/np.maximum(saturation(tt,p,mm),1e-6),0,1.5) for qq,tt,p,mm in zip([q,q2,q3],[T1,T2,T3],PRESSURES,masses)])
        RH=(rh[0]*transport.m+rh[1]*4000+rh[2]*2200)/(transport.m+6200); cloud=np.clip((RH-.40)/.6,0,1)
        # Reflectivity/grey absorptance closures (not independently calibrated).
        albL=np.clip(.18+.45*np.divide(snow,30*l,out=np.zeros_like(snow),where=lmask),.18,.66)
        albS=.08+.51*(1-np.exp(-hs/.2));albK=.10+.46*(1-np.exp(-hk/.2))
        sw_after=sol*(1-.10-.16*cloud); swair=sw_after*.22; swsurf=sw_after*.78
        swL=l*swsurf*(1-albL);swS=s*swsurf*(1-albS);swK=k*swsurf*(1-albK); netSW=swair+swL+swS+swK
        # Downward longwave independent of surface emission; second call closes actual surface flux.
        down,_,_=longwave([T1,T2,T3],[q,q2,q3],masses,np.zeros_like(T1),radmode)
        # ice skin solved by monotone bisection with longwave emission and conductive resistance.
        def skin(T,h,sw,frac):
          # Only solve ice-covered cells; Newton robust monotonic root, boundary T phase.
          sel=(h>.001)&(frac>1e-10); result=T.copy()
          if sel.any():
            tt=T[sel]; hh=h[sel]; Q=sw[sel]/frac[sel]; dd=down[sel]; aa=T1[sel]; kc=KI/np.maximum(hh,.015)
            x=tt.copy()
            for j in range(6):
              f=Q+dd-rad(x)+9*(aa-x)-kc*(x-tt); deriv=-4*SIG*np.maximum(x+273.15,0)**3-9-kc
              x=np.minimum(tt,np.maximum(-120.,x-f/deriv))
            result[sel]=x
          return result
        Sskin=skin(Ts,hs,swS,s); Kskin=skin(Tk,hk,swK,k)
        LWl=l*rad(Tl);LWs=s*rad(Sskin);LWk=k*rad(Kskin);LW=LWl+LWs+LWk
        hL=9*l*(T1-Tl);hS=9*s*(T1-Sskin);hK=9*k*(T1-Kskin)
        down,OLR,lwheat=longwave([T1,T2,T3],[q,q2,q3],masses,LW,radmode)
        # moisture bulk exchange from humidity difference, available mass & energy; open-water fraction/ice suppression.
        # profile effective qsat column; exchange <= 3% per 6h, step-scale coefficient
        qeq=qsat(T1); p,u,v,err=g.pressure_wind(T1);maxWind=max(maxWind,err)
        if enabled: u,v=transport.u,transport.v
        wind=np.minimum(np.hypot(u,v),25.)
        exch=np.minimum(.5,1.2*.0012*(3+wind)*dt/transport.m)
        eL=np.minimum(soil,l*np.maximum(saturation(Tl,101325.,transport.m)*.78-q,0)*exch)
        eS=np.minimum(ls*.0004,s*np.maximum(saturation(Ts,101325.,transport.m)*.80-q,0)*exch*np.exp(-hs/.08)); eK=np.minimum(lk*.0004,k*np.maximum(saturation(Tk,101325.,transport.m)*.80-q,0)*exch*np.exp(-hk/.08))
        # vapor latent enters q, sensible heat from liquid mass enters lower atmosphere (reference 0C)
        A1+=(.78*swair+lwheat[0]-hL-hS-hK)*dt
        A2+=(.22*swair*(4/6.2)+lwheat[1])*dt
        A3+=(.22*swair*(2.2/6.2)+lwheat[2])*dt
        landE+=(swL+l*down-LWl+hL)*dt-LV*eL
        Es+=(swS+s*down-LWs+hS)*dt-LV*eS-CP*Ts*eS
        Ek+=(swK+k*down-LWk+hK)*dt-LV*eK-CP*Tk*eK
        A1+=CP*(Ts*eS+Tk*eK)
        soil-=eL;ms-=eS;mk-=eK;q+=eL+eS+eK
        # Separate layer sensible/vapor redistribution and conservative moist-static exchange.
        aa,qq,swap=vertical([A1,A2,A3],[q,q2,q3],masses,dt);A1,A2,A3=aa;q,q2,q3=qq
        A1=g.diffusion(A1,K);A2=g.diffusion(A2,K*1.6);A3=g.diffusion(A3,K*1.6)
        q=g.diffusion(q,K*.7);q2=g.diffusion(q2,K*.7);q3=g.diffusion(q3,K*.7)
        T1=A1/C1;zup=np.maximum(0,z-np.where(u>=0,np.roll(z,1,1),np.roll(z,-1,1)))
        aa,qq,prec=condense([A1,A2,A3],[q,q2,q3],masses,dt,np.clip(1-.00008*zup*l,.60,1.));A1,A2,A3=aa;q,q2,q3=qq
        Pmass=prec.sum(axis=0);pL=Pmass*l;pS=Pmass*s;pK=Pmass*k
        plSnow=pL*np.clip((1-Tl)/2,0,1);snow+=plSnow;soil+=pL-plSnow;ms+=pS;mk+=pK;A1+=LF*plSnow
        # precipitation added at reference 0C; snow over water not independently tracked (water mass remains).
        melt=np.minimum(snow,np.maximum(landE,0)/LF);melt=np.minimum(melt,l*np.maximum(Tl,0)*.6*dt/21600);snow-=melt;soil+=melt;landE-=melt*LF
        runoff=np.minimum(soil,np.maximum(0,soil-l*140)+np.maximum(0,soil-l*60)*.006*dt/21600);soil-=runoff
        # monthly catchment routing remains independent. Globally return runoff in ocean freshwater at reference enthalpy.
        ro=avg(runoff);total_runoff+=ro;ms+=s*ro/avg(s)
        Ts2,Is2,ls2,sal2=phase(Es,ms,ss);Tk2,Ik2,lk2,_=phase(Ek,mk,sk)
        # finite deep heat exchange and liquid ocean tracer exchange; diffusion is not a solved current.
        Tdeep=np.divide(Ed,s*CD,out=np.zeros_like(Ed),where=smask);dh=transport.vertical_coefficient()*s*(Tdeep-Ts2)*dt;Es+=dh;Ed-=dh
        transport.max_deep_heat_exchange_Wm2=max(transport.max_deep_heat_exchange_Wm2,float(np.max(abs(dh/dt))))
        Es,ss=g.ocean_pairs(Ts2,ls2,ss,Es,dt,s,'sea')
        Ts2,Is2,ls2,sal2=phase(Es,ms,ss);Tk2,Ik2,lk2,_=phase(Ek,mk,sk)
        ice_m=np.divide(Is2,s*917,out=np.zeros_like(Is2),where=smask);lake_ice=np.divide(Ik2,k*917,out=np.zeros_like(Ik2),where=kmask)
        dI=Is2-Is;grossMelt+=avg(np.maximum(-dI,0));grossFreeze+=avg(np.maximum(dI,0)); maxI=max(maxI,float(ice_m.max()))
        # track exact salt/mass and all heat including radiation to space
        expect=avg(netSW-OLR)*dt;energy_ext+=expect;year_ext+=expect
        e1tot=(avg(A1+A2+A3+landE+Es+Ek+Ed+LV*(q+q2+q3)-LF*snow)+transport.mechanical());w1tot=avg(ms+mk+soil+snow+q+q2+q3)+runoffstock
        maxE=max(maxE,abs(e1tot-oldE-expect));maxW=max(maxW,abs(w1tot-oldW));maxSalt=max(maxSalt,abs(avg(ss+sk)-initial_salt))
        minimum_water=min(minimum_water,float(np.min(ms[smask])),float(np.min(mk[kmask])))
        maxS=max(maxS,float(np.max(sal2[smask]))); assert np.all(np.isfinite(A1)) and np.all(np.isfinite(Es)) and min(q.min(),q2.min(),q3.min())>-1e-8 and soil.min()>-1e-8 and snow.min()>-1e-8 and ss.min()>-1e-8
        if maxS>80.001 or minimum_water<=0: raise RuntimeError(f'brine/water physical domain failure {label} year {yr+1} day {d} sal {maxS} min {minimum_water}')
        vals=[A1/C1,A2/C2,np.divide(landE,l*CL,out=T1.copy(),where=lmask),np.where(smask,Ts2,0),np.where(kmask,Tk2,0),ice_m,lake_ice,pL,runoff,eL,snow,soil,pS+pK,eS+eK,netSW,OLR,np.where(smask,sal2,0),u,v,cloud,A3/C3,q,q2,q3,down,np.full_like(q,sum(swap)),prec[0],prec[1],prec[2]]
        for j,vv in enumerate(vals):
          w=1 if j in (7,8,9,12,13,25,26,27,28) else 1/nsub
          yrdata[j]+=vv*w
          if yr==years-1:acc[md[d],j]+=vv*w
    rec={'year':yr+1,'air_C':avg(yrdata[0])/days,'land_C':avg(yrdata[2]*l)/avg(l)/days,'sea_C':avg(yrdata[3]*s)/avg(s)/days,'sea_ice_m':avg(yrdata[5]*s)/avg(s)/days,'lake_ice_m':avg(yrdata[6]*k)/avg(k)/days,'land_rain_mm':avg(yrdata[7])/avg(l),'land_runoff_mm':avg(yrdata[8])/avg(l),'land_ET_mm':avg(yrdata[9])/avg(l),'net_TOA_Wm2':year_ext/(days*DL),'gross_ice_melt_kg_m2_ocean':grossMelt/avg(s),'gross_ice_freeze_kg_m2_ocean':grossFreeze/avg(s),'energy_residual_Jm2':(avg(A1+A2+A3+landE+Es+Ek+Ed+LV*(q+q2+q3)-LF*snow)+transport.mechanical())-total_energy-energy_ext,'water_residual_mm':avg(ms+mk+soil+snow+q+q2+q3)+runoffstock-initial_water,'salt_residual_kg_m2':avg(ss+sk)-initial_salt,'period_air_RMS_change_C':None if prev is None else float(np.sqrt(np.mean((yrdata[0]-prev[0])**2))/days)}
    yearly.append(rec)
    if yr in (1,3,5) or yr==years-1:
      np.savez_compressed(P/f'{label}-year{yr+1}.npz',air_C=(yrdata[0]/days).astype(np.float32),sea_C=(yrdata[3]/days).astype(np.float32),rain_mm_grid=yrdata[7].astype(np.float32),ice_m=(yrdata[5]/days).astype(np.float32))
    (P/f'{label}-progress.json').write_text(json.dumps(yearly,indent=2))
    prev=yrdata.copy();print(label,json.dumps(rec),round(time.monotonic()-tstart,1),flush=True)
  for j in range(len(fields)):
   if j not in (7,8,9,12,13,25,26,27,28):acc[:,j]/=np.maximum(1,np.bincount(md[:days],minlength=12))[:,None,None]
  np.savez_compressed(P/f'{label}-monthly.npz',fields=acc.astype(np.float32),field_names=np.array(fields),land=l.astype(np.float32),sea=s.astype(np.float32),lake=k.astype(np.float32),height=z.astype(np.float32),lat=np.degrees(g.lat),lon=np.degrees(g.lon))
  res={'name':label,'H':H,'W':W,'years':years,'steps_per_day':nsub,'physical_dt_seconds':dt,'init':init,'air_diffusivity_m2s':K,'upper_emissivity':eps2,'periods':yearly,'max_step_heat_residual_Jm2':maxE,'max_step_water_residual_mm':maxW,'max_salt_residual_kg_m2':maxSalt,'max_wind_force_residual_m_s2':maxWind,'max_sea_ice_m':maxI,'max_salinity_psu':maxS,'min_water_cell_kg_m2grid':minimum_water,'annual_sun_Wm2':float(np.mean([g.sun(d+.5).mean() for d in range(365)])),'elapsed_seconds':time.monotonic()-tstart,'accepted':False,'days_per_run_year':days,'transport_enabled':enabled,'transport_dtmax':dtmax,'transport_metrics':transport.metrics(),'mixing_enabled':mixing,'radiation_mode':radmode,'layer_capacities_J_m2K':[C0,C2,C3],'layer_pressures_Pa':PRESSURES.tolist(),'layer_heights_m':HEIGHTS.tolist(),'dissipation_J_m2':{k:v for k,v in vars(transport).items() if k.startswith('heat_')}}
  end_res=reservoirs();changes={k:end_res[k]-init_res[k] for k in init_res}
  res['storage_budget']={'initial_Jm2':init_res,'final_Jm2':end_res,'change_Jm2':changes,'summed_change_Jm2':sum(changes.values()),'net_TOA_integrated_Jm2':energy_ext,'closure_residual_Jm2':sum(changes.values())-energy_ext}
  (P/f'{label}-audit.json').write_text(json.dumps(res,indent=2))
if __name__=='__main__':
 arg=sys.argv[1];H=int(sys.argv[2]);days=int(sys.argv[3]);sub=int(sys.argv[4]);init=sys.argv[5];dtmax=float(sys.argv[6]);enabled=bool(int(sys.argv[7]))
 run(arg,H,1,sub,init,float(sys.argv[9]) if len(sys.argv)>9 else 160000.,.82,dtmax,days,enabled,bool(int(sys.argv[8])) if len(sys.argv)>8 else True,sys.argv[10] if len(sys.argv)>10 else 'band')
