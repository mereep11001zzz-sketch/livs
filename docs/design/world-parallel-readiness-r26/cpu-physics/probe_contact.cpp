// Isolated contact law probe: uses the actual solver implementation, no native authority.
#include "safety_bridge.cpp"
#include <iostream>
#include <iomanip>
int main(){
 double cfg[]={1.4,.1,.85,140,55,70,80,120,12000,18000},starts[]={-.5,-.8,1.9,-.8};
 auto p=static_cast<S*>(livs_r26_create(cfg,starts,nullptr,0));
 if(!p)return 1;
 std::cout<<std::setprecision(17)<<"compression_target,point_speed,hand_speed,cap,z,force,compression,closure,dissipation_rate\n";
 for(double d:{-.010,0.,.0001,.003,.008,.015,.025,.026})
 for(double v:{-.15,-.05,0.,.05,.15})
 for(double hv:{-.10,-.03,0.,.03,.10})
 for(double cap:{0.,20.,60.,100.})
 for(double z:{0.,.021}){
  p->a[1]=.72;p->a[2]=0;p->a[3]=v;p->a[4]=0;
  setfeet(*p,0,{.2,0,-.4});sethand(*p,0,{.2,.72+d,z});
  auto q=contact(*p,0,.2,cap,hv);
  std::cout<<d<<','<<v<<','<<hv<<','<<cap<<','<<z<<','<<q.f<<','<<q.compression<<','<<q.closing<<','<<q.dissipation<<'\n';
 }
 livs_r26_destroy(p);
}
