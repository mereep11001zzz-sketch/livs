// R08 supplementary liquid-only saturated parcel reference; no precipitation model.
const G=9.81,PREF=100000,TR=273.15,CPD=1004,CPV=1850,CPL=4180,RD=287.05,RV=461.5,LV0=2500800;
const DLCP=CPV-CPL,LOFF=LV0-DLCP*TR,EPS=RD/RV;
const p0=90000,T0=290,r0=.012,k=(RD+RV*r0)/(CPD+CPV*r0);
const L=T=>LOFF+DLCP*T,es=T=>611.21*Math.exp(LOFF/RV*(1/TR-1/T)+DLCP/RV*Math.log(T/TR));
const rs=(T,p)=>EPS*es(T)/(p-es(T));
const dryT=p=>T0*(p/p0)**k;
function bisect(a,b,f){const s=Math.sign(f(a));if(s===Math.sign(f(b)))throw Error("not bracketed");for(let j=0;j<80;j++){const c=(a+b)/2;if(Math.sign(f(c))===s)a=c;else b=c}return(a+b)/2}
const lclP=bisect(70000,p0,p=>rs(dryT(p),p)-r0), lclT=dryT(lclP);
function rhs(T,p,retain){const e=es(T),s=rs(T,p),de=e*L(T)/(RV*T*T),dT=EPS*p*de/(p-e)**2,dp=-EPS*e/(p-e)**2;const rl=retain?r0-s:0;return((RD+RV*s)*T/p-L(T)*dp)/(CPD+CPV*s+CPL*rl+L(T)*dT)}
function path(p,n,retain){let T=lclT,dp=(p-lclP)/n;for(let i=0;i<n;i++){let t=lclP+i*dp,k1=rhs(T,t,retain),k2=rhs(T+dp*k1/2,t+dp/2,retain),k3=rhs(T+dp*k2/2,t+dp/2,retain),k4=rhs(T+dp*k3,t+dp,retain);T+=dp*(k1+2*k2+2*k3+k4)/6}const rv=rs(T,p),rl=retain?r0-rv:0;return{T,rv,rl,exported:r0-rv-rl,waterResidual:r0-rv-rl-(retain?0:r0-rv)}}
function entropy(T,p,rv,rl){const e=p*rv/(EPS+rv),pd=p-e;return CPD*Math.log(T/TR)-RD*Math.log(pd/PREF)+rv*(CPL*Math.log(T/TR)+L(T)/T-RV*Math.log(e/es(T)))+rl*CPL*Math.log(T/TR)}
const s0=entropy(T0,p0,r0,0);
const rhoT=(T,rv,rl)=>T*(1+rv/EPS)/(1+rv+rl);
const result={lcl:{p_Pa:lclP,T_K:lclT,z_m:(CPD+CPV*r0)/(1+r0)*(T0-lclT)/G},endpoints:{}};
for(const p of [85000,70000]){
  let retain=path(p,512,true),fall=path(p,512,false),r256=path(p,256,true),f256=path(p,256,false);
  const entT=bisect(250,lclT,T=>entropy(T,p,rs(T,p),r0-rs(T,p))-s0);
  result.endpoints[p]={retain,fall,step_error_retain:Math.abs(retain.T-r256.T),step_error_fall:Math.abs(fall.T-f256.T),entropy_root_T_K:entT,entropy_error_K:Math.abs(entT-retain.T)};
  if(p===70000){const env=rhoT(279.35,.002,0);result.endpoints[p].buoyancy={retain:G*(rhoT(retain.T,retain.rv,retain.rl)/env-1),fall:G*(rhoT(fall.T,fall.rv,0)/env-1),wrong_omit_loading:G*(rhoT(retain.T,retain.rv,0)/env-1)}}
}
console.log(JSON.stringify(result,null,2));
