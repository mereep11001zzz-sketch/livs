#include "physics_bridge.h"
#include <fstream>
#include <iostream>
#include <iomanip>
#include <vector>
#include <cmath>
#include <cstdlib>
#include <limits>
#include <string>
#include <cstring>
using std::vector;using std::string;
void require(bool v,const char* n){if(!v){std::cerr<<n<<"\n";std::exit(1);}}
vector<char> save(void*p){vector<char>b(livs_r12_phys_save(p,nullptr,0));require(!b.empty(),"empty snapshot");require(livs_r12_phys_save(p,b.data(),b.size())==b.size(),"size");return b;}
double command(int tick,int profile){if(profile==1)return 0;if(profile==2)return tick<=120?1000.:0.;return tick<=120?1000.:tick<=150?0.:tick<=210?-800.:0.;}
void row(std::ofstream&o,void*p,int mode,int prof,const string&phase,int tick){
 unsigned c[2];require(livs_r12_phys_contacts(p,c)==0,"contact");for(int i=0;i<2;i++){
 double x[7],v[6];require(livs_r12_phys_pose(p,i,x)==0&&livs_r12_phys_velocity(p,i,v)==0,"get");
 o<<mode<<','<<prof<<','<<phase<<','<<tick<<','<<i<<','<<command(tick,prof);for(double d:x)o<<','<<d;for(double d:v)o<<','<<d;o<<','<<c[0]<<','<<c[1]<<'\n';}
}
void tick(void*p,int t,int prof){require(livs_r12_phys_step(p,command(t,prof),0)==0,"tick");}
int main(int argc,char**argv){
 string base=argc>1?argv[1]:"results";std::ofstream o(base+"/pose.csv");o<<std::setprecision(17)<<"mode,profile,phase,tick,body,cmd_vx,x_mm,y_mm,z_mm,qx,qy,qz,qw,vx_mm_s,vy_mm_s,vz_mm_s,wx,wy,wz,added,persisted\n";
 for(int mode=0;mode<3;mode++)for(int prof=0;prof<3;prof++){
 auto*p=livs_r12_phys_create_case(mode);require(p,"create");auto orig=save(p);
 for(auto v:{std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN(),1200.001}){require(livs_r12_phys_step(p,v,0)!=0,"bad accepted");require(save(p)==orig,"invalid advanced");}
 require(livs_r12_phys_step(p,1000,1000)!=0&&save(p)==orig,"diagonal invalid advanced");
 vector<int> cuts={1,20,36,60,119,120,121,150,210,240};vector<vector<char>> snaps;
 for(int t=0;t<=500;t++){if(t)tick(p,t,prof);row(o,p,mode,prof,"continuous",t);for(auto c:cuts)if(c==t)snaps.push_back(save(p));}
 auto final=save(p);livs_r12_phys_destroy(p);
 p=livs_r12_phys_create_case(mode);for(int t=0;t<=500;t++){if(t)tick(p,t,prof);row(o,p,mode,prof,"replay",t);}require(save(p)==final,"replay final mismatch");livs_r12_phys_destroy(p);
 for(size_t j=0;j<cuts.size();j++){
 p=livs_r12_phys_create_case(mode);auto&b=snaps[j];require(livs_r12_phys_load(p,b.data(),b.size())==0,"restore");
 require(save(p)==b,"restore immediate");for(int t=cuts[j]+1;t<=500;t++){tick(p,t,prof);row(o,p,mode,prof,"restore-"+std::to_string(cuts[j]),t);}
 require(save(p)==final,"restore final mismatch");livs_r12_phys_destroy(p);}
 }
 std::cout<<"9 profiles, 90 checkpoints, invalid inputs immutable, final bytes exact\n";
}
