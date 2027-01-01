#include "physics_bridge.h"
#include <fstream>
#include <iostream>
#include <iomanip>
#include <vector>
#include <cmath>
#include <cstdlib>
#include <limits>
#include <string>
#include <array>
using std::vector;using std::string;
void req(bool v,const char*n){if(!v){std::cerr<<n<<"\n";std::exit(1);}}
struct Scenario{double px,pz,bx,bz;int axis,profile;};
const Scenario cases[]={
 {800,-1500,1250,-1500,0,0}, // R12 comparator, X move then reverse
 {3250,-900,3250,-450,1,0}, // Z crossing, then reverse
 {800,-1500,4500,-1500,0,0}, // far box
 {3250,-900,3250,-450,1,1}, // no input
 {3250,-900,3250,-450,1,2}, // opposite direction
 {7150,450,7150,900,1,3}, // actual native temporary obstruction
 {7150,450,7150,900,1,4}, // actual native persistent obstruction
};
void* make(int m,int c){auto&s=cases[c];return livs_r13_phys_create_case(m,s.px,s.pz,s.bx,s.bz);}
vector<char> save(void*p){vector<char>b(livs_r13_phys_save(p,nullptr,0));req(b.size()>44,"empty snapshot");req(livs_r13_phys_save(p,b.data(),b.size())==b.size(),"size");return b;}
std::array<double,2> command(int c,int t){auto&s=cases[c];double v=s.profile==3?(t<=260?1000.:0.):s.profile==4?(t<=120?1000.:0.):s.profile==1?0:s.profile==2?(t<=120?-1000.:0.):(t<=120?1000.:t<=150?0.:t<=210?-800.:0.);return s.axis?std::array<double,2>{0,v}:std::array<double,2>{v,0};}
void step(void*p,int c,int t){auto v=command(c,t);req(livs_r13_phys_step(p,v[0],v[1])==0,"tick");}
void row(std::ofstream&o,void*p,int m,int c,const string&phase,int t){
 unsigned co[2];req(!livs_r13_phys_contacts(p,co),"contact");auto v=command(c,t);
 for(int i=0;i<2;i++){
  double x[7],u[6];req(!livs_r13_phys_pose(p,i,x)&&!livs_r13_phys_velocity(p,i,u),"get");
  o<<m<<','<<c<<','<<phase<<','<<t<<','<<i<<','<<v[0]<<','<<v[1];
  for(double q:x)o<<','<<q;for(double q:u)o<<','<<q;o<<','<<co[0]<<','<<co[1]<<'\n';
 }
}
int main(int argc,char**argv){
 string base=argc>1?argv[1]:"results";std::ofstream o(base+"/pose.csv");
 o<<std::setprecision(17)<<"mode,case,phase,tick,body,cmd_vx,cmd_vz,x_mm,y_mm,z_mm,qx,qy,qz,qw,vx_mm_s,vy_mm_s,vz_mm_s,wx,wy,wz,added,persisted\n";
 req(!livs_r13_phys_create_case(-1,800,-1500,1250,-1500),"invalid mode");
 req(!livs_r13_phys_create_case(3,800,-1500,1250,-1500),"invalid mode");
 req(!livs_r13_phys_create_case(0,800,-1500,800,-1500),"overlap");
 req(!livs_r13_phys_create_case(0,800,-3000,1250,-1500),"floor");
 req(!livs_r13_phys_create_case(0,800,-1500,1250,NAN),"NaN");
 const vector<int> cuts={1,10,60,119,120,151,210,260};
 for(int m=0;m<3;m++)for(int c=0;c<7;c++){
  void*p=make(m,c);req(p,"create");auto b=save(p);
  for(double bad:{INFINITY,NAN,1201.0f})req(livs_r13_phys_step(p,bad,0)!=0&&save(p)==b,"bad immutable");
  req(livs_r13_phys_step(p,1000,1000)!=0&&save(p)==b,"diagonal");
  void*q=make((m+1)%3,c);auto qb=save(q);req(livs_r13_phys_load(q,b.data(),b.size())!=0&&save(q)==qb,"wrong mode");livs_r13_phys_destroy(q);
  q=make(m,(c==0?1:0));qb=save(q);req(livs_r13_phys_load(q,b.data(),b.size())!=0&&save(q)==qb,"wrong geometry");livs_r13_phys_destroy(q);
  vector<vector<char>> snaps;
  for(int t=0;t<=360;t++){if(t)step(p,c,t);row(o,p,m,c,"continuous",t);for(int cut:cuts)if(t==cut)snaps.push_back(save(p));}
  auto final=save(p);livs_r13_phys_destroy(p);
  p=make(m,c);for(int t=0;t<=360;t++){if(t)step(p,c,t);row(o,p,m,c,"replay",t);}req(save(p)==final,"replay mismatch");livs_r13_phys_destroy(p);
  for(size_t j=0;j<cuts.size();j++){
   p=make(m,c);auto&b=snaps[j];req(!livs_r13_phys_load(p,b.data(),b.size()),"restore");req(save(p)==b,"restore bytes");
   for(int t=cuts[j]+1;t<=360;t++){step(p,c,t);row(o,p,m,c,"restore-"+std::to_string(cuts[j]),t);}
   req(save(p)==final,"restore final");livs_r13_phys_destroy(p);
  }
 }
 std::cout<<"21 profiles, 168 restore cuts, invalid initial/input/config rejection, all final state bytes exact\n";
}
