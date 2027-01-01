// R09 bridge trace at native ticks, save and reconstruct trusted exact state.
#include "physics_bridge.h"
#include <array>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <string>
#include <vector>
#include <memory>
using Ptr=std::unique_ptr<void,decltype(&livs_jolt_destroy)>;
struct Row{std::array<double,7> p;std::array<double,6> v;};
Row row(void* p){Row r{};if(livs_jolt_pose(p,r.p.data())||livs_jolt_velocity(p,r.v.data()))std::exit(2);return r;}
bool equal(const Row&a,const Row&b){return !std::memcmp(a.p.data(),b.p.data(),sizeof(a.p))&&!std::memcmp(a.v.data(),b.v.data(),sizeof(a.v));}
void step(void*p){if(livs_jolt_step(p))std::exit(3);}
void emit(const std::string& phase,int tick,const Row&r){
 std::cout<<phase<<','<<tick;for(double x:r.p)std::cout<<','<<x;for(double x:r.v)std::cout<<','<<x;std::cout<<'\n';
}
int main(int argc,char**argv){
 if(argc!=2)return 2;
 auto a=Ptr(livs_jolt_create(),livs_jolt_destroy);if(!a)return 2;
 std::cout<<std::setprecision(17)<<"phase,tick,x_mm,y_mm,z_mm,qx,qy,qz,qw,vx_mm_s,vy_mm_s,vz_mm_s,wx_rad_s,wy_rad_s,wz_rad_s\n";
 std::vector<Row> timeline;
 for(int t=0;t<=600;t++){
  if(t)step(a.get());timeline.push_back(row(a.get()));emit("continuous",t,timeline.back());
 }
 // Independent from-tick-zero replay, the method native integration can use.
 auto b=Ptr(livs_jolt_create(),livs_jolt_destroy);
 for(int t=0;t<=600;t++){if(t)step(b.get());auto q=row(b.get());if(!equal(q,timeline[t]))return 4;emit("replay",t,q);}
 for(int cut:{0,1,3,6,20,100,300}){
  auto c=Ptr(livs_jolt_create(),livs_jolt_destroy);for(int i=0;i<cut;i++)step(c.get());
  auto n=livs_jolt_save(c.get(),nullptr,0);std::vector<char> bytes(n);
  if(n==0||livs_jolt_save(c.get(),bytes.data(),bytes.size())!=n)return 5;
  std::string name=std::string(argv[1])+"/checkpoint-"+std::to_string(cut)+".bin";
  std::ofstream file(name,std::ios::binary);file.write(bytes.data(),bytes.size());file.close();
  auto d=Ptr(livs_jolt_create(),livs_jolt_destroy);
  if(livs_jolt_load(d.get(),bytes.data(),bytes.size()))return 6;
  for(int t=cut;t<=600;t++){if(t>cut)step(d.get());auto q=row(d.get());if(!equal(q,timeline[t])){std::cerr<<"restore difference cut "<<cut<<" tick "<<t<<"\n";return 7;}if(t==cut||t==600)emit("restore-"+std::to_string(cut),t,q);}
 }
 if(livs_jolt_step(nullptr)!=1||livs_jolt_pose(nullptr,nullptr)!=1||livs_jolt_load(nullptr,nullptr,0)!=1)return 8;
}
