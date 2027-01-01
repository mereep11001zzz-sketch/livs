#include "physics_bridge.h"
#include <fstream>
#include <iostream>
#include <iomanip>
#include <vector>
#include <cstdlib>
using std::vector;using std::string;
void req(bool x,const char*n){if(!x){std::cerr<<n<<"\n";std::exit(1);}}
vector<char> save(void*p){vector<char>b(livs_r13_phys_save(p,nullptr,0));req(!b.empty(),"empty");req(livs_r13_phys_save(p,b.data(),b.size())==b.size(),"save");return b;}
void row(std::ofstream&o,void*p,int dur,int tick,const char*phase){unsigned c[2];req(!livs_r13_phys_contacts(p,c),"contact");for(int i=0;i<2;i++){double x[7],v[6];req(!livs_r13_phys_pose(p,i,x)&&!livs_r13_phys_velocity(p,i,v),"pose");o<<dur<<','<<phase<<','<<tick<<','<<i;for(double q:x)o<<','<<q;for(double q:v)o<<','<<q;o<<','<<c[0]<<','<<c[1]<<'\n';}}
void* create(){return livs_r13_phys_create_case(0,7150,450,7150,900);}
int main(int argc,char**argv){
 string path=argc>1?argv[1]:"results/native-pose.csv";std::ofstream o(path);o<<std::setprecision(17)<<"duration,phase,tick,body,x_mm,y_mm,z_mm,qx,qy,qz,qw,vx_mm_s,vy_mm_s,vz_mm_s,wx,wy,wz,added,persisted\n";
 for(int dur:{0,120,260,270}){
  auto*p=create();req(p,"create");vector<vector<char>> snapshots;vector<int> cuts={10,120,260,270,360,514};
  for(int t=0;t<=600;t++){if(t)req(!livs_r13_phys_step(p,0,t<=dur?1000:0),"step");row(o,p,dur,t,"continuous");for(int c:cuts)if(c==t)snapshots.push_back(save(p));}
  auto final=save(p);livs_r13_phys_destroy(p);
  for(size_t i=0;i<cuts.size();i++){p=create();req(!livs_r13_phys_load(p,snapshots[i].data(),snapshots[i].size()),"load");req(save(p)==snapshots[i],"snapshot exact");for(int t=cuts[i]+1;t<=600;t++){req(!livs_r13_phys_step(p,0,t<=dur?1000:0),"restore step");row(o,p,dur,t,("restore-"+std::to_string(cuts[i])).c_str());}req(save(p)==final,"final");livs_r13_phys_destroy(p);}
 }
 std::cout<<"Native scenario durations 0/120/260/270, 600 ticks, 24 restore cuts exact\n";
}
