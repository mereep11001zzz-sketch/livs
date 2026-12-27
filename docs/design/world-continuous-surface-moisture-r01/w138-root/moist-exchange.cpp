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
double sum(A a){return a[0]+a[1]+a[2];}
struct Box{A w,u,soil,snow,surf,heat,evap,prec,snowfall,melt,transport_w,transport_u,runoffW,runoffU;};
State st(Box&b,int j){return eq(D/H,b.w[j]/H,b.u[j]/H);}
void tr(Box&b,double dt){ // exact matrix exp of generator rate*(cyclic upwind−identity)
 double x=-std::log(1-.35)*dt/6;A z={0,0,0};double p=std::exp(-x);
 for(int k=0;k<40;k++){z[k%3]+=p;p*=x/(k+1);}
 double Z=sum(z);for(double &v:z)v/=Z;
 A w=b.w,u=b.u;
 for(int j=0;j<3;j++){b.w[j]=0;b.u[j]=0;for(int k=0;k<3;k++){int i=(j-k+3)%3;b.w[j]+=z[k]*w[i];b.u[j]+=z[k]*u[i];}b.transport_w[j]+=b.w[j]-w[j];b.transport_u[j]+=b.u[j]-u[j];}
}
A ext(double day){double s=std::sin(2*M_PI*(day+.5)/56.);return {291+2*s,286+7*s,270+7*s};}
void op(Box&b,int how,double dt,A te){
 for(int j=0;j<3;j++){
   if(how==4){ // runoff liquid transfers mass and estimated sensible energy between boxes; surface T prescribed
      if(j==0)continue;double q=std::max(0.,b.soil[j]-25.),h=q*el(te[j]);b.soil[j]-=q;b.soil[0]+=q;b.surf[j]-=h;b.surf[0]+=h;b.runoffW[j]-=q;b.runoffW[0]+=q;b.runoffU[j]-=h;b.runoffU[0]+=h;continue;
   }
   if(how==3){double m=std::min(b.snow[j],std::max(te[j]-T0,0.)*1.5*dt/24);b.snow[j]-=m;b.soil[j]+=m;b.surf[j]+=m*LF;b.heat[j]+=m*LF;b.melt[j]+=m;continue;}
   auto s=st(b,j);
   if(how==0){double h=D*717*(te[j]-s.T)*(-std::expm1(-dt/24));b.u[j]+=h;b.heat[j]+=h;}
   if(how==1){double room=std::max(0.,rsat(s.T,s.T<T0)*H-s.v*H);A rates={4,1.8,.8};double m=std::min({b.soil[j],rates[j]*dt/24.,(-std::expm1(-std::log(2)*dt/6))*room}),h=m*ev(te[j]);b.soil[j]-=m;b.w[j]+=m;b.u[j]+=h;b.surf[j]-=h;b.evap[j]+=m;}
   if(how==2){double f=-std::expm1(-dt/6);double r=s.l*H*f, snow=s.i*H*f,h=r*el(s.T)+snow*ei(s.T);b.w[j]-=r+snow;b.u[j]-=h;b.soil[j]+=r;b.snow[j]+=snow;b.surf[j]+=h;b.prec[j]+=r+snow;b.snowfall[j]+=snow;}
 }
}
void sim(double dt,bool symmetric,std::ostream&daily,std::ostream&summary){
 Box b{};b.w={10,7,4};b.soil={1000,15,15};b.snow={0,0,5};A T={291,287,268};for(int j=0;j<3;j++)b.u[j]=D*CVD*(T[j]-T0)+b.w[j]*ev(T[j]);
 A w0,u0;for(int j=0;j<3;j++){w0[j]=b.w[j]+b.soil[j]+b.snow[j];u0[j]=b.u[j];}
 double mw=0,me=0,gw=0,ge=0;int n=std::lround(56*24/dt),per=std::lround(24/dt);
 for(int k=0;k<n;k++){double day=(k+.5)*dt/24;A te=ext(day);
   if(symmetric){for(int opi=0;opi<=4;opi++)op(b,opi,dt/2,te);tr(b,dt);for(int opi=4;opi>=0;opi--)op(b,opi,dt/2,te);}
   else{tr(b,dt);for(int opi=0;opi<=4;opi++)op(b,opi,dt,te);}
   A Werr,Eerr;
   for(int j=0;j<3;j++){auto s=st(b,j);Werr[j]=b.w[j]+b.soil[j]+b.snow[j]-w0[j]-b.transport_w[j]-b.runoffW[j];Eerr[j]=b.u[j]+b.surf[j]-u0[j]-b.heat[j]-b.transport_u[j]-b.runoffU[j];mw=std::max(mw,std::abs(Werr[j]));me=std::max(me,std::abs(Eerr[j]));if(b.soil[j]<-1e-9||b.w[j]<-1e-9||b.snow[j]<-1e-9||s.rh>1+1e-10)throw std::runtime_error("state");if((k+1)%per==0)daily<<symmetric<<","<<dt<<","<<(k+1)/per<<","<<j<<","<<b.prec[j]<<","<<b.evap[j]<<","<<b.snow[j]<<","<<s.T<<","<<Werr[j]<<","<<Eerr[j]<<"\n";}
   gw=std::max(gw,std::abs(sum(Werr)));ge=std::max(ge,std::abs(sum(Eerr)));
 }
 if(mw>1e-8||me>1e-4) throw std::runtime_error("balance");
 summary<<symmetric<<","<<dt<<","<<b.prec[0]<<","<<b.prec[1]<<","<<b.prec[2]<<","<<b.evap[2]<<","<<b.snow[2]<<","<<b.melt[2]<<","<<mw<<","<<me<<","<<gw<<","<<ge<<"\n";
}
int main(int argc,char**argv){std::cout<<std::setprecision(17);if(argc>1&&std::string(argv[1])=="eos"){double d,w,u;while(std::cin>>d>>w>>u){auto x=eq(d,w,u);std::cout<<x.T<<","<<x.v<<","<<x.l<<","<<x.i<<","<<x.p<<","<<x.rh<<","<<x.U<<"\n";}return 0;}
 std::ofstream d("w138-root/box-daily.csv"),s("w138-root/box-summary.csv");d<<std::setprecision(17);s<<std::setprecision(17);d<<"symmetric,dt_h,day,box,precip_mm,evap_mm,snow_mm,T_K,water_error_mm,energy_error_J_m2\n";s<<"symmetric,dt_h,ocean_P_mm,coast_P_mm,highland_P_mm,highland_ET_mm,highland_snow_mm,highland_melt_mm,max_local_water_error_mm,max_local_energy_error_J_m2,max_global_water_error_mm,max_global_energy_error_J_m2\n";for(bool sy:{false,true})for(double dt:{6.,3.,1.5,.75,.375})sim(dt,sy,d,s);
}
