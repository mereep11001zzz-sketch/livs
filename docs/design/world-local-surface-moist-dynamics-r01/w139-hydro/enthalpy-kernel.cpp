#include <cmath>
#include <algorithm>
extern "C" {
double sat(double T) {
 double e=611.2*std::exp(17.67*std::max(-80.,std::min(60.,T))/(std::max(-80.,std::min(60.,T))+243.5));
 return 1500.*.622*e/(100000.-e);
}
// reference T=0C. Units: kg/m2 water, J/m2 enthalpy, degC.
void condense(double* H,double* V,double* T,double* P,double* Hp,double* Qcap,int N) {
 constexpr double CD=1500.*1004., LV=2500000., CV=1850., CL=4186.;
 for(int i=0;i<N;i++){
  const double h=H[i],m=V[i];
  double t=(h-LV*m)/(CD+CV*m),vp=m,prec=0.,hp=0.,extra=0.;
  auto fun=[&](double x){double w=std::min(m,sat(x));return (CD+m*CL)*x+w*(LV+(CV-CL)*x)-h;};
  // If thermal state would exceed allowed closure domain, explicit external heat removal.
  // Finite upper bound avoids extending empirical saturation law outside its stated range.
  if(t>60. || (m>sat(t) && fun(60.)<0.)){
   t=60.;vp=std::min(m,sat(t));prec=m-vp;hp=prec*CL*t;
   double hafter=CD*t+vp*(LV+CV*t);extra=hafter+hp-h;H[i]=hafter;
  }else if(m>sat(t)){
   double lo=t,hi=60.;
   // If available energy is much smaller than latent heat, root is close.
   double cur=.5*(lo+hi);
   for(int j=0;j<14;j++){
    double fv=fun(cur);if(fv>0.)hi=cur;else lo=cur;
    if(std::abs(fv)<1e-4){lo=hi=cur;break;}
    double eps=.0001, d=(fun(cur+eps)-fun(cur-eps))/(2*eps);
    double next=cur-fv/d;
    cur=(std::isfinite(next)&&next>lo&&next<hi)?next:.5*(lo+hi);
   }
   for(int j=0;j<25 && hi-lo>1e-8;j++){double mid=.5*(lo+hi);if(fun(mid)>0.)hi=mid;else lo=mid;}
   t=.5*(lo+hi);vp=std::min(m,sat(t));prec=m-vp;hp=prec*CL*t;
   // Reconstruct exact enthalpy from conservation; T solved again from residual after precipitation.
   H[i]=h-hp;t=(H[i]-LV*vp)/(CD+CV*vp);
  }
  V[i]=vp;T[i]=t;P[i]=prec;Hp[i]=hp;Qcap[i]=extra;
 }
}
}
