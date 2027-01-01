// R11 independent capsule-proxy reciprocal-contact test and exact clock/checkpoint replay.
#include "physics_bridge.h"
#include <array>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <string>
#include <vector>
#include <memory>
using Ptr=std::unique_ptr<void,decltype(&livs_r11_phys_destroy)>;
struct Row{std::array<double,7> p;std::array<double,6> v;};
using Pair=std::array<Row,2>;
Pair state(void* p){Pair r{};for(int b=0;b<2;b++)if(livs_r11_phys_pose(p,b,r[b].p.data())||livs_r11_phys_velocity(p,b,r[b].v.data()))std::exit(2);return r;}
bool equal(const Pair&a,const Pair&b){for(int i=0;i<2;i++)if(std::memcmp(a[i].p.data(),b[i].p.data(),sizeof(a[i].p))||std::memcmp(a[i].v.data(),b[i].v.data(),sizeof(a[i].v)))return false;return true;}
void step(void*p){if(livs_r11_phys_step(p))std::exit(3);}
void emit(int mode,const std::string& phase,int tick,const Pair&r,void* p){
 unsigned c[2];if(livs_r11_phys_contacts(p,c))std::exit(9);
 for(int b=0;b<2;b++){std::cout<<mode<<','<<phase<<','<<tick<<','<<b;for(double x:r[b].p)std::cout<<','<<x;for(double x:r[b].v)std::cout<<','<<x;std::cout<<','<<c[0]<<','<<c[1]<<'\n';}
}
int main(int argc,char**argv){
 if(argc!=2)return 2;
 std::cout<<std::setprecision(17)<<"mode,phase,tick,body,x_mm,y_mm,z_mm,qx,qy,qz,qw,vx_mm_s,vy_mm_s,vz_mm_s,wx_rad_s,wy_rad_s,wz_rad_s,added,persisted\n";
 for(int mode=0;mode<4;mode++){
  int steps=mode==0?600:60;
  auto a=Ptr(livs_r11_phys_create_case(mode),livs_r11_phys_destroy);if(!a)return 2;
  std::vector<Pair> timeline;
  for(int t=0;t<=steps;t++){if(t)step(a.get());timeline.push_back(state(a.get()));emit(mode,"continuous",t,timeline.back(),a.get());}
  auto b=Ptr(livs_r11_phys_create_case(mode),livs_r11_phys_destroy);
  for(int t=0;t<=steps;t++){if(t)step(b.get());auto q=state(b.get());if(!equal(q,timeline[t]))return 4;emit(mode,"replay",t,q,b.get());}
  if(mode)continue;
  for(int cut:{0,1,2,3,4,6,8,12,20,100,300}){
   auto c=Ptr(livs_r11_phys_create(),livs_r11_phys_destroy);for(int i=0;i<cut;i++)step(c.get());
   auto n=livs_r11_phys_save(c.get(),nullptr,0);std::vector<char> bytes(n);
   if(n==0||livs_r11_phys_save(c.get(),bytes.data(),n)!=n)return 5;
   std::string name=std::string(argv[1])+"/checkpoint-"+std::to_string(cut)+".bin";
   std::ofstream file(name,std::ios::binary);file.write(bytes.data(),bytes.size());file.close();
   auto d=Ptr(livs_r11_phys_create(),livs_r11_phys_destroy);
   if(livs_r11_phys_load(d.get(),bytes.data(),bytes.size()))return 6;
   for(int t=cut;t<=steps;t++){if(t>cut)step(d.get());auto q=state(d.get());if(!equal(q,timeline[t])){std::cerr<<"restore difference cut "<<cut<<" tick "<<t<<"\n";return 7;}if(t==cut||t==steps)emit(mode,"restore-"+std::to_string(cut),t,q,d.get());}
  }
 }
 if(livs_r11_phys_step(nullptr)!=1||livs_r11_phys_pose(nullptr,0,nullptr)!=1||livs_r11_phys_create_case(4)!=nullptr)return 8;
}
