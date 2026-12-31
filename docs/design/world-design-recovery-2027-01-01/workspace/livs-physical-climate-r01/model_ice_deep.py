"""R02 sensitivity: finite deep heat slab and conductive ice surface, no full ocean dynamics."""
from pathlib import Path
import numpy as np, json, csv, sys, hashlib
P=Path(__file__).resolve().parent; B=P.parent
H,W=150,300; factor=10; R=1250000.; AREA=4*np.pi*R*R/(H*W); dt=21600.; LV=2.5e6; LF=334000.; LI=917*LF
CD=1025*3990*150; KD=1.2; KI=2.2
S0=1361.; tilt=np.radians(23.4); Tf=-1.8
MONTHS=np.array([31,28,31,30,31,30,31,31,30,31,30,31]); md=np.repeat(np.arange(12),MONTHS)
geo=B/'livs-minashiro-south-r02/N08-geography-design-r02.npz'
f=np.load(geo); land=f['land']; sea=f['sea']; z=f['z'].astype(float)
def agg(a): return a.reshape(H,factor,W,factor).mean(axis=(1,3))
L=agg(land); S=agg(sea); WAT=1-L
Z=agg(np.where(land,z,0))/np.maximum(L,1e-20)
LAT=np.arcsin(1-2*(np.arange(H)+.5)/H)[:,None]; LON=(np.arange(W)+.5)*2*np.pi/W-np.pi
# Effective surface land & air heat capacities, ocean/water slab mixed depth 25m.
CL=6e6; CA=1e7; CW=1025*3990*25
# linear OLR closure (W/m2), not spectral radiative transfer; tuned parameters are candidates.
A=205.; BB=2.1; HCO=16.; F_AIR=.23
# A streamfunction supplies conservative horizontal exchanges; it is NOT a momentum solution.
# Vertex psi is zero along coast/poles for ocean, so face-volume transport is divergence free.
def stream(which,day=0):
    vlat=np.arcsin(np.clip(1-2*np.arange(H+1)/H,-1,1))[:,None]
    vlon=np.arange(W)*2*np.pi/W-np.pi
    if which=='air':
        # zonal belt sign alternates with latitude; planetary wave shifts by season
        psi=2.5*np.sin(3*vlat)+.6*np.cos(vlon*3+2*np.pi*day/365)*np.cos(vlat)**2
        psi=np.broadcast_to(psi,(H+1,W)).copy()
    else:
        vp=np.zeros((H+1,W),bool)
        ok=S>.7
        vp[1:H]=ok[:-1]&ok[1:]&np.roll(ok[:-1],1,axis=1)&np.roll(ok[1:],1,axis=1)
        # gyre-like candidate bounded by contiguous wet corner geometry
        psi=np.where(vp,.08*np.sin(2*vlat)*np.sin(2*vlon+.4)+.03*np.cos(3*vlon)*np.cos(vlat),0.)
    # east from north-to-south psi difference, south from west-to-east
    E=np.roll(psi[1:]-psi[:-1],-1,axis=1)
    N=psi[1:]-np.roll(psi[1:],-1,axis=1); N[-1]=0
    div=E-np.roll(E,1,axis=1)+N-np.vstack([np.zeros((1,W)),N[:-1]])
    assert np.max(abs(div))<1e-12
    return E,N
oe,os=stream('ocean')
# all ocean face transfers contained in open-coast interior; heat diffusion restricted to shared sea fraction.
def adv(x, concentration,e,s):
    fx=e*np.where(e>=0,concentration,np.roll(concentration,-1,axis=1))
    fy=s*np.where(s>=0,concentration,np.vstack([concentration[1:],concentration[-1:]]))
    return x-fx+np.roll(fx,1,axis=1)-fy+np.vstack([np.zeros((1,W)),fy[:-1]])
def diffuse(x,c,k,mask=1.):
    m=np.broadcast_to(mask,x.shape)
    fx=k*np.minimum(m,np.roll(m,-1,axis=1))*(c-np.roll(c,-1,axis=1))
    fy=k*np.minimum(m,np.vstack([m[1:],m[-1:]]))*(c-np.vstack([c[1:],c[-1:]])); fy[-1]=0
    return x-fx+np.roll(fx,1,axis=1)-fy+np.vstack([np.zeros((1,W)),fy[:-1]])
def sun(day):
    dec=np.arcsin(np.sin(tilt)*np.sin(2*np.pi*(day-79)/365))
    h=np.arccos(np.clip(-np.tan(LAT)*np.tan(dec),-1,1))
    Q=S0/np.pi*(h*np.sin(LAT)*np.sin(dec)+np.cos(LAT)*np.cos(dec)*np.sin(h))
    return np.maximum(0,Q),h*24/np.pi
def sat(T):
    # bulk precipitable-water saturation closure; actual column integral needs pressure/profile.
    return 20.*np.exp(np.clip(17.67*T/(T+243.5),-12,3.5))
def skin(e):
    # e is relative to seawater freezing; negative energy is latent ice equivalent.
    # ice skin cooling is a zero-layer diagnostic, not stored sensible ice temperature.
    thick=np.maximum(-e,0)/LI
    return np.where(e>=0,Tf+e/CW,Tf-18*thick/(thick+1.2)),thick
def surface(e,ta,sw):
    t,h=skin(e)
    cond=KI/np.maximum(h,.01)
    # diagnostic skin energy balance through ice, no explicit ice sensible storage
    ts=np.minimum(Tf,(sw+HCO*ta+cond*Tf)/(HCO+cond))
    return np.where(e>=0,t,ts),h
def avg(a):return float(np.mean(a))
def run(label,years=6,solar=1.,humidity=1.,airmix=.055,ocmix=.012,init='warm'):
    truth=[]
    zonal=26-44*np.sin(LAT)**2
    if init=='cold':zonal=zonal-12
    ea=CA*np.broadcast_to(zonal,(H,W)).copy()
    el=L*CL*(zonal-.006*Z); ew=WAT*CW*(zonal-Tf)
    ed=WAT*CD*(2+6*np.cos(LAT)**2-Tf)
    soil=L*72.; snow=L*np.zeros((H,W)); q=np.broadcast_to(sat(zonal)*.50,(H,W)).copy()
    liquid=avg(WAT*25000.); runoffstock=0.
    cumE=cumW=0.; maxER=maxWR=0.; startE=avg(ea+el+ew+ed+LV*q-LF*snow); startW=avg(soil+snow+q)+liquid+runoffstock
    accum=np.zeros((12,14,H,W),dtype=float); prev=None; annual=[]
    for year in range(years):
        yr=np.zeros((14,H,W))
        ay_in=ay_out=0.; ert=wr=0.
        for d in range(365):
            Q,daylight=sun(d+.5); Q=Q*solar
            ae,ass=stream('air',d)
            # scale air flow without violating donor positivity. Same global factor => divergence unchanged.
            out=np.maximum(ae,0)+np.maximum(-np.roll(ae,1,axis=1),0)+np.maximum(ass,0)+np.maximum(-np.vstack([np.zeros((1,W)),ass[:-1]]),0)
            sc=min(1.,.40/max(float(out.max()),1e-20)); ae*=sc;ass*=sc
            for sub in range(4):
                beforeE=avg(ea+el+ew+ed+LV*q-LF*snow); beforeW=avg(soil+snow+q)+liquid+runoffstock
                ta=ea/CA; tl=np.divide(el,CL*L,out=ta.copy(),where=L>0)
                e=np.divide(ew,WAT,out=np.zeros_like(ew),where=WAT>0); tw,ice=skin(e)
                # diagnosed lower atmosphere temperature above land. No free energy from lapse adjustment.
                tal=ta-.006*Z; surfacew=np.where(WAT>0,tw,0.)
                cloud=np.clip(q/np.maximum(sat(ta),.1),0,1)
                al=np.clip(.21+.42*np.divide(snow,L*30,out=np.zeros_like(snow),where=L>0),.21,.68)
                aw=.07+.50*(1-np.exp(-ice/.25))
                sw=Q*(1-.20*cloud)*(L*(1-al)+WAT*(1-aw))
                swl=Q*(1-.20*cloud)*L*(1-al)*(1-F_AIR)
                sww=Q*(1-.20*cloud)*WAT*(1-aw)*(1-F_AIR)
                olr=np.maximum(40,A+BB*ta)
                tw,ice=surface(e,ta,np.divide(sww,WAT,out=np.zeros_like(sww),where=WAT>0))
                hl=HCO*L*(tl-tal); hw=HCO*WAT*(tw-ta)
                # evaporation requires liquid/soil water + energy; ice coverage suppresses ocean evap.
                eu=np.maximum(0,sat(tw)*.80-q)*.055*WAT*np.exp(-ice/.15)*humidity
                eu=np.minimum(eu, np.maximum(0, (sww*dt+np.maximum(ew,0)*.005)/LV))
                et=np.minimum(soil,np.maximum(0,sat(tl)*.75-q)*.025*L*humidity)
                et=np.minimum(et,np.maximum(0,(swl*dt+np.maximum(el,0)*.02)/LV))
                soil-=et; q+=et+eu; liquid-=avg(eu)
                el+=swl*dt-hl*dt-LV*et; ew+=sww*dt-hw*dt-LV*eu
                ea+=(F_AIR*sw+hl+hw-olr)*dt
                # Deep heat exchange is internal; no prescribed limitless heat source.
                td=Tf+np.divide(ed,CD*WAT,out=np.zeros_like(ed),where=WAT>0)
                tm=Tf+np.maximum(e,0)/CW
                flux=KD*WAT*(td-tm)*dt
                ew+=flux; ed-=flux
                # Advect energy anomaly and vapour separately; both strictly conservative.
                ea=adv(ea,ea,ae,ass); ea=diffuse(ea,ea,airmix)
                q=adv(q,q,ae,ass);q=diffuse(q,q,.025)
                # Liquid ocean sensible heat only; ice motion and salt/deep circulation not resolved.
                ec=np.maximum(np.divide(ew,WAT,out=np.zeros_like(ew),where=WAT>0),0)
                ew=adv(ew,ec,oe,os); ew=diffuse(ew,np.maximum(np.divide(ew,WAT,out=np.zeros_like(ew),where=WAT>0),0),ocmix,S)
                ed=diffuse(ed,np.divide(ed,WAT,out=np.zeros_like(ed),where=WAT>0),.002,S)
                ta=ea/CA; tl=np.divide(el,CL*L,out=ta.copy(),where=L>0)
                tal=ta-.006*Z; tw,ice=surface(np.divide(ew,WAT,out=np.zeros_like(ew),where=WAT>0),ta,np.divide(sww,WAT,out=np.zeros_like(sww),where=WAT>0))
                # Orographic condensation: upwind terrain difference from candidate flow, not wind dynamics.
                upwest=np.roll(Z,1,axis=1); upeast=np.roll(Z,-1,axis=1)
                uplift=np.maximum(0,Z-np.where(ae>=0,upwest,upeast))
                cap=L*sat(tal)+WAT*sat(ta); cap*=np.clip(1-.00015*uplift,.65,1.)
                p=np.minimum(q,np.maximum(q-.72*cap,0)*.27)
                pl=p*L; pw=p*WAT; snowfall=pl*np.clip((1-tl)/2,0,1)
                q-=p; snow+=snowfall; soil+=pl-snowfall; liquid+=avg(pw)
                ea+=LV*p+LF*snowfall
                # Snow melt transfers latent energy from land; no forced melt or hard temperature clipping.
                melt=np.minimum(snow,np.maximum(el,0)/LF); melt=np.minimum(melt,np.maximum(tl,0)*L*.9)
                snow-=melt; soil+=melt; el-=LF*melt
                drainage=np.maximum(0,soil-L*140)
                base=np.maximum(0,soil-L*60)*.008
                runoff=np.minimum(soil,drainage+base);soil-=runoff;runoffstock+=avg(runoff)
                afterE=avg(ea+el+ew+ed+LV*q-LF*snow); afterW=avg(soil+snow+q)+liquid+runoffstock
                expect=avg(sw-olr)*dt
                maxER=max(maxER,abs(afterE-beforeE-expect)); maxWR=max(maxWR,abs(afterW-beforeW))
                cumE+=expect; ay_in+=avg(sw)*dt;ay_out+=avg(olr)*dt
                assert q.min()>-1e-8 and soil.min()>-1e-8 and snow.min()>-1e-8 and liquid>0
                # report intensive diagnostics and extensive mass fluxes per land/water fraction
                tl=np.divide(el,CL*L,out=ta.copy(),where=L>0)
                tw,ice=surface(np.divide(ew,WAT,out=np.zeros_like(ew),where=WAT>0),ta,np.divide(sww,WAT,out=np.zeros_like(sww),where=WAT>0))
                vals=[ta,tl,tw,ice,pl,runoff,et,snow,soil,pw,eu,sw,olr,q]
                for k,v in enumerate(vals):
                    mul=1 if k in (4,5,6,9,10) else .25
                    yr[k]+=v*mul
                    if year==years-1:accum[md[d],k]+=v*mul
        ay={ 'year':year+1,'air_C':avg(yr[0])/365,'land_C':avg(yr[1]*L)/avg(L)/365,'water_skin_C':avg(yr[2]*WAT)/avg(WAT)/365,'ice_m':avg(yr[3]*WAT)/avg(WAT)/365,'land_rain_mm':avg(yr[4])/avg(L),'land_runoff_mm':avg(yr[5])/avg(L),'land_ET_mm':avg(yr[6])/avg(L),'net_TOA_Wm2':(ay_in-ay_out)/(365*86400),'snow_end_mm':avg(snow)/avg(L),'soil_end_mm':avg(soil)/avg(L),'energy_drift_from_start_Jm2':avg(ea+el+ew+ed+LV*q-LF*snow)-startE-cumE,'water_drift_from_start_mm':avg(soil+snow+q)+liquid+runoffstock-startW }
        annual.append(ay); print(label, json.dumps(ay),flush=True)
        if year==years-2:prev=yr.copy()
    for k in (0,1,2,3,7,8,11,12,13):accum[:,k]/=MONTHS[:,None,None]
    assert np.isfinite(accum).all()
    np.savez_compressed(P/f'{label}-monthly.npz',fields=accum.astype(np.float32),land=L.astype(np.float32),sea=S.astype(np.float32),height=Z.astype(np.float32),east_ocean=oe.astype(np.float32),south_ocean=os.astype(np.float32),lat=np.degrees(LAT[:,0]),lon=np.degrees(LON))
    result={'label':label,'years':years,'solar_factor':solar,'evaporation_factor':humidity,'air_diffusion':airmix,'ocean_diffusion':ocmix,'initial':init,'grid':[H,W],'annual':annual,'max_step_energy_residual_Jm2':maxER,'max_step_water_residual_mm':maxWR,'last_year_air_map_rms_change_C':float(np.sqrt(np.mean((yr[0]-prev[0])**2))/365),'last_year_ocean_map_rms_change_C':float(np.sqrt(np.mean(((yr[2]-prev[2])*WAT)**2))/365),'last_year_runoff_rms_change_mm':float(np.sqrt(np.mean((yr[5]-prev[5])**2))),'sun_annual_global_Wm2':float(np.mean([sun(d+.5)[0].mean() for d in range(365)])),'ocean_face_divergence_max':float(np.max(abs(oe-np.roll(oe,1,axis=1)+os-np.vstack([np.zeros((1,W)),os[:-1]])))),'water_runoff_reservoir_not_routed_in_model':True,'qualified':False}
    (P/f'{label}-audit.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':
    arg=sys.argv[1] if len(sys.argv)>1 else 'BASE'
    if arg=='ICE_DEEP':run(arg,3)
    elif arg=='BASE':run(arg,6)
    elif arg=='LOW_SUN':run(arg,6,.97)
    elif arg=='COLD_INIT':run(arg,6,init='cold')
    elif arg=='WEAK_TRANSPORT':run(arg,6,1.,1.,.025,.004)
    elif arg=='DRY_EVAP':run(arg,6,1.,.70)
