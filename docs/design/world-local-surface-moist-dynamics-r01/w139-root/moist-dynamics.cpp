#include <array>
#include <algorithm>
#include <cmath>
#include <iostream>
#include <fstream>
#include <iomanip>
#include <stdexcept>
#include <string>
#include <vector>
using A=std::array<double,3>;
constexpr double T0=273.16,ET=611.657,RD=287.05,CPD=1004,CVD=CPD-RD,RV=461.5,CPV=1850,CVV=CPV-RV,CL=4186,CI=2106,LV=2500800,LF=333550,UV=LV-RV*T0;
constexpr double H=1000,D=1000;
double rsat(double t,bool ice){double cp=ice?CI:CL, L0=ice?LV+LF:LV,dc=CPV-cp;return ET*std::exp((L0-dc*T0)/RV*(1/T0-1/t)+dc/RV*std::log(t/T0))/(RV*t);}
double ev(double t){return UV+CVV*(t-T0);}double el(double t){return CL*(t-T0);}double ei(double t){return -LF+CI*(t-T0);}
double energy(double t,double d,double w,bool ice){double v=std::min(w,rsat(t,ice)),c=w-v;return d*CVD*(t-T0)+v*ev(t)+c*(ice?ei(t):el(t));}
struct State{double T,v,l,i,p,rh,U;};
State eq(double d,double w,double U){
 if(!(d>0&&w>=0&&std::isfinite(U))||U<energy(200,d,w,true)||U>energy(350,d,w,false))throw std::runtime_error("invalid EOS input");
 double ui=energy(T0,d,w,true),ul=energy(T0,d,w,false);bool cold=U<ui,warm=U>ul,plateau=!cold&&!warm;
 double lo=warm?T0:200,hi=cold?T0:350;
 for(int k=0;k<64;k++){double m=(lo+hi)/2;if(energy(m,d,w,cold)<U)lo=m;else hi=m;}
 double t=plateau?T0:(lo+hi)/2;
 double tv=T0+(U-w*UV)/(d*CVD+w*CVV);
 bool uns=tv>=200&&tv<=350&&w<=rsat(tv,tv<T0);if(uns)t=tv;
 double v=uns?w:std::min(w,rsat(t,t<T0)),c=w-v;
 double l=uns?0:plateau?(U-ui)/LF:warm?c:0;
 l=std::clamp(l,0.0,c);double i=c-l;
 double out=d*CVD*(t-T0)+v*ev(t)+l*el(t)+i*ei(t);
 return {t,v,l,i,(RD*d+RV*v)*t,v/rsat(t,t<T0),out};
}
// Independent 1-D periodic finite volume demonstration. Conserved [dry mass, total water, momentum, total energy] densities.
using V=std::array<double,4>;
using Grid=std::vector<V>;
constexpr double LENGTH=20000, DUR=60.;
struct Prim{State e;double rho,u,a;};
Prim prim(V x){double rho=x[0]+x[1],u=x[2]/rho;auto e=eq(x[0],x[1],x[3]-.5*rho*u*u);
 // conservative upper acoustic speed bound: frozen dry gamma is upper bound for this equilibrium mixture (direct numerical check separately).
 return {e,rho,u,std::sqrt(1.4*e.p/rho)};}
V make(double d,double w,double t,double v,bool equilibrium=true){double i=equilibrium?energy(t,d,w,t<T0):d*CVD*(t-T0)+w*ev(t);double rho=d+w;return {d,w,rho*v,i+.5*rho*v*v};}
V f(V x,Prim p){return{x[0]*p.u,x[1]*p.u,x[2]*p.u+p.e.p,(x[3]+p.e.p)*p.u};}
bool MUSCL=false;
double mm(double a,double b){return a*b<=0?0:std::copysign(std::min(std::abs(a),std::abs(b)),a);}
Grid rhs(const Grid&g,double dx){int n=g.size();Grid z(n);std::vector<Prim> p;for(auto x:g)p.push_back(prim(x));for(int i=0;i<n;i++){int j=(i+1)%n;V xl=g[i],xr=g[j];Prim pl=p[i],pr=p[j];if(MUSCL){int im=(i+n-1)%n,jp=(j+1)%n;for(int k=0;k<4;k++){xl[k]+=.5*mm(g[i][k]-g[im][k],g[j][k]-g[i][k]);xr[k]-=.5*mm(g[j][k]-g[i][k],g[jp][k]-g[j][k]);}try{pl=prim(xl);pr=prim(xr);}catch(...){xl=g[i];xr=g[j];pl=p[i];pr=p[j];}}auto l=f(xl,pl),r=f(xr,pr);double a=std::max(std::abs(pl.u)+pl.a,std::abs(pr.u)+pr.a);
 for(int k=0;k<4;k++){double F=.5*(l[k]+r[k]-a*(xr[k]-xl[k]));z[i][k]-=F/dx;z[j][k]+=F/dx;}}return z;}
void transport(Grid&g,double dt,double dx){ // SSP RK2 in time, first-order Rusanov flux in space;
 auto a=rhs(g,dx);Grid v=g;for(size_t i=0;i<g.size();i++)for(int k=0;k<4;k++)v[i][k]+=dt*a[i][k];auto b=rhs(v,dx);for(size_t i=0;i<g.size();i++)for(int k=0;k<4;k++)g[i][k]=.5*(g[i][k]+v[i][k]+dt*b[i][k]);}
struct Store{double w,energy,mom,rain=0,evap=0,cooling=0;};
void src(Grid&g,std::vector<Store>&s,double dx,double dt,int scenario,double time){
 if(scenario<2)return;
 for(size_t i=0;i<g.size();i++){auto p=prim(g[i]);double x=(i+.5)*dx;
 // A finite surface store; evaporation carries internal vapor energy at 290K. Condensed water removal carries internal energy + co-moving kinetic energy and momentum.
 double evap=(scenario==3? .000010*std::exp(-std::pow((x-4500.)/2000.,2)):0)*dt;
 evap=std::min(evap,s[i].w);g[i][1]+=evap;g[i][3]+=evap*ev(290);s[i].w-=evap;s[i].energy-=evap*ev(290);s[i].evap+=evap;
 if(scenario==3){double cooling=-120*std::exp(-std::pow((x-13000.)/2200.,2))*dt;g[i][3]+=cooling;s[i].energy-=cooling;s[i].cooling-=cooling;}
 p=prim(g[i]);double l=p.e.l*(-std::expm1(-dt/20.)),ice=p.e.i*(-std::expm1(-dt/20.));double m=l+ice;
 double e=l*el(p.e.T)+ice*ei(p.e.T)+.5*m*p.u*p.u;
 g[i][1]-=m;g[i][2]-=m*p.u;g[i][3]-=e;s[i].w+=m;s[i].energy+=e;s[i].mom+=m*p.u;s[i].rain+=m;
 }
}
V total(Grid&g,std::vector<Store>&s,double dx){V r={};for(size_t i=0;i<g.size();i++){r[0]+=g[i][0]*dx;r[1]+=(g[i][1]+s[i].w)*dx;r[2]+=(g[i][2]+s[i].mom)*dx;r[3]+=(g[i][3]+s[i].energy)*dx;}return r;}
Grid init(int n,int sc){Grid g(n);for(int i=0;i<n;i++){double x=(i+.5)*LENGTH/n,t=2*M_PI*x/LENGTH;
 if(sc==0)g[i]=make(1.1,.008,290,7);
 if(sc==1) {double d=1.1*(1+.0001*std::sin(t));double temp=290*std::pow(d/1.1,RD/CVD);g[i]=make(d,0,temp,0);}
 if(sc==2){double d=1.1,w=.008+.012*std::exp(-std::pow((x-7000.)/2300.,2)),T=294-12*std::exp(-std::pow((x-10000.)/2200.,2));g[i]=make(d,w,T,0);}
 if(sc==3){double d=1.12,w=.009+.008*std::exp(-std::pow((x-4000.)/2000.,2)),T=290-11*std::exp(-std::pow((x-13000.)/2700.,2));g[i]=make(d,w,T,6);}
 if(sc==4){ // unsaturated passive moisture contact at uniform p and u with exact advection
 double d=1.1,w=.006+.0015*std::sin(t);double T=95000/(RD*d+RV*w);g[i]=make(d,w,T,12);}
 }
 return g;}
void run(int sc,int n,double cfl,std::ostream&summary,std::ostream&profile){double dx=LENGTH/n;Grid g=init(n,sc),g0=g;std::vector<Store>s(n,Store{.04,100000.,0});auto init=total(g,s,dx);double t=0;V worst{};int steps=0;double maxrh=0,minwater=1,maxwind=0,minT=400,maxT=0,initerr=0;
 while(t<DUR-1e-10){double a=0;for(auto x:g){auto p=prim(x);a=std::max(a,std::abs(p.u)+p.a);}double dt=std::min({cfl*dx/a,DUR-t,.5});
 if(sc==2||sc==3)src(g,s,dx,dt/2,sc,t);transport(g,dt,dx);if(sc==2||sc==3)src(g,s,dx,dt/2,sc,t+dt/2);
 t+=dt;steps++;auto now=total(g,s,dx);for(int k=0;k<4;k++)worst[k]=std::max(worst[k],std::abs(now[k]-init[k]));for(auto x:g){auto p=prim(x);maxrh=std::max(maxrh,p.e.rh);minwater=std::min(minwater,x[1]);minT=std::min(minT,p.e.T);maxT=std::max(maxT,p.e.T);maxwind=std::max(maxwind,std::abs(p.u));if(p.e.rh>1+1e-10||x[0]<=0||x[1]<0)throw std::runtime_error("invalid physical state");}}
 double rain=0,evap=0,cool=0,exact=0,unchanged=0,uf=0;for(int i=0;i<n;i++){auto p=prim(g[i]),p0=prim(g0[i]);double x=(i+.5)*dx;rain+=s[i].rain*dx;evap+=s[i].evap*dx;cool+=s[i].cooling*dx;for(int k=0;k<4;k++)unchanged=std::max(unchanged,std::abs(g[i][k]-g0[i][k]));if(sc==4){double w=.006+.0015*std::sin(2*M_PI*(x-12*DUR)/LENGTH);exact+=std::abs(w-g[i][1])/n;}if(sc==1){double a=std::sqrt(1.4*RD*290),ue=-a*.0001*std::cos(2*M_PI*x/LENGTH)*std::sin(2*M_PI*a*DUR/LENGTH);exact+=std::abs(ue-p.u)/n;}uf=std::max(uf,std::abs(p.u-p0.u));profile<<sc<<","<<n<<","<<cfl<<","<<x<<","<<p0.e.T<<","<<p.e.T<<","<<p0.e.p<<","<<p.e.p<<","<<p.u<<","<<p.e.v<<","<<p.e.l+p.e.i<<","<<s[i].rain<<","<<s[i].evap<<","<<s[i].w<<"\n";}
 summary<<sc<<","<<n<<","<<cfl<<","<<steps<<","<<rain<<","<<evap<<","<<cool<<","<<worst[0]<<","<<worst[1]<<","<<worst[2]<<","<<worst[3]<<","<<maxrh<<","<<minwater<<","<<minT<<","<<maxT<<","<<maxwind<<","<<exact<<","<<unchanged<<","<<uf<<"\n";
}
int main(int argc,char**argv){MUSCL=argc>1&&std::string(argv[1])=="muscl";std::string which=MUSCL?"muscl-":"";std::ofstream o("w139-root/"+which+"dynamics-summary.csv"),p("w139-root/"+which+"dynamics-profile.csv");o<<std::setprecision(17);p<<std::setprecision(17);o<<"scenario,n,cfl,steps,rain_kg_m2,evap_kg_m2,cooling_J_m2,dry_err,water_err,momentum_err,energy_err,max_rh,min_water,min_T,max_T,max_wind,analytic_L1,uniform_change,max_velocity_change\n";p<<"scenario,n,cfl,x_m,initial_T,final_T,initial_P,final_P,velocity,vapor,cloud,rain,evap,surface_water\n";for(int sc=0;sc<5;sc++){for(int n:{64,128,256}){if(MUSCL&&sc==0&&n!=128)continue;run(sc,n,.35,o,p);}if(sc>=2&&sc<=3)run(sc,256,.175,o,p);}}
