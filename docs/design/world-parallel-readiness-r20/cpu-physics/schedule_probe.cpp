#include "physics_bridge.h"
#include <fstream>
#include <iostream>
#include <iomanip>
#include <sstream>
#include <vector>
#include <map>
#include <cmath>
#include <cstdlib>
#include <limits>
#include <algorithm>
using std::vector;using std::string;using std::map;
void req(bool b,const char*n){if(!b){std::cerr<<n<<"\n";std::exit(1);}}
struct Span{int lo,hi;double vx,vz,rx,rz;};
struct Case{int mode,ticks;double px,pz,rx,rz,ax,az,bx,bz;vector<Span>s;vector<int> cuts;};
vector<char> save(void*p){vector<char>b(livs_r19_phys_save(p,nullptr,0));req(!b.empty(),"empty");req(livs_r19_phys_save(p,b.data(),b.size())==b.size(),"save");return b;}
vector<double> command(const Case&c,int t){for(auto&s:c.s)if(t>=s.lo&&t<=s.hi)return {s.vx,s.vz,s.rx,s.rz};return {0.,0.,0.,0.};}
void step(void*p,const Case&c,int t){auto v=command(c,t);req(!livs_r19_phys_step(p,v[0],v[1],v[2],v[3]),"step");}
void* make(const Case&c){return livs_r19_phys_create_case(c.mode,c.px,c.pz,c.rx,c.rz,c.ax,c.az,c.bx,c.bz);}
void row(std::ofstream&o,void*p,const Case&c,const string&name,int tick,const string&phase){
 unsigned co[12];req(!livs_r19_phys_contacts(p,co),"contact");auto v=command(c,tick);double f[2];req(!livs_r19_phys_drive(p,f),"drive");
 for(int i=0;i<4;i++){
  double x[7],u[6];req(!livs_r19_phys_pose(p,i,x)&&!livs_r19_phys_velocity(p,i,u),"pose");
  o<<name<<','<<phase<<','<<tick<<','<<i<<','<<v[0]<<','<<v[1]<<','<<v[2]<<','<<v[3];for(double q:x)o<<','<<q;for(double q:u)o<<','<<q;for(unsigned q:co)o<<','<<q;for(double q:f)o<<','<<q;o<<'\n';
 }
}
int main(int argc,char**argv){
 req(argc==3,"schedule_probe profiles.tsv output.csv");std::ifstream in(argv[1]);req(bool(in),"schedule open");
 string line;map<string,Case> cases;
 while(std::getline(in,line)){if(line.empty()||line[0]=='#')continue;std::istringstream r(line);string tag,name;r>>tag>>name;req(!name.empty(),"schedule syntax");if(tag=="CASE"){Case c;req(bool(r>>c.mode>>c.ticks>>c.px>>c.pz>>c.rx>>c.rz>>c.ax>>c.az>>c.bx>>c.bz),"case syntax");req(c.ticks>0&&c.ticks<=5000&&!cases.count(name),"duplicate/invalid case");cases.emplace(name,c);}
 else if(tag=="SPAN"){req(cases.count(name),"SPAN before CASE");Span s;req(bool(r>>s.lo>>s.hi>>s.vx>>s.vz>>s.rx>>s.rz),"span syntax");auto&c=cases[name];req(s.lo>=1&&s.lo<=s.hi&&s.hi<=c.ticks&&std::isfinite(s.vx)&&std::isfinite(s.vz)&&std::hypot(s.vx,s.vz)<=1200&&std::hypot(s.rx,s.rz)<=1200,"span limits");for(auto&a:c.s)req(s.hi<a.lo||s.lo>a.hi,"overlapping spans");c.s.push_back(s);}
 else if(tag=="CUT"){req(cases.count(name),"CUT before CASE");int t;req(bool(r>>t)&&t>0&&t<cases[name].ticks,"cut limits");cases[name].cuts.push_back(t);}
 else req(false,"unknown schedule tag");
 string extra;req(!(r>>extra),"extra tokens");
 }
 req(!cases.empty(),"no cases");
 for(auto&kv:cases){auto*p=make(kv.second);req(p,"invalid initial geometry");livs_r19_phys_destroy(p);}
 std::ofstream o(argv[2]);o<<std::setprecision(17)<<"case,phase,tick,body,cmd_vx,cmd_vz,cmd_rx,cmd_rz,x_mm,y_mm,z_mm,qx,qy,qz,qw,vx_mm_s,vy_mm_s,vz_mm_s,wx,wy,wz,ar_added,ar_persisted,aa_added,aa_persisted,ab_added,ab_persisted,ra_added,ra_persisted,rb_added,rb_persisted,boxes_added,boxes_persisted,aya_drive_N,ren_drive_N\n";
 int total=0;
 for(auto&kv:cases){
  auto&n=kv.first;auto&c=kv.second;auto*p=make(c);req(p,"create");auto init=save(p);
  for(double bad:{INFINITY,NAN,1201.0f})req(livs_r19_phys_step(p,bad,0,0,0)!=0&&save(p)==init,"invalid command immutable");
  req(livs_r19_phys_step(p,1000,1000,0,0)!=0&&save(p)==init,"invalid diagonal");
  req(livs_r19_phys_step(p,0,0,1201,0)!=0&&save(p)==init,"invalid Ren command immutable");
  auto wrong=c;wrong.bz+=10;auto*wp=make(wrong);if(wp){req(livs_r19_phys_load(wp,init.data(),init.size())!=0,"geometry-bound restore");livs_r19_phys_destroy(wp);}
  vector<int> cuts={1,10,60,c.ticks/2,c.ticks-1};
  if(!c.cuts.empty())cuts=c.cuts;else for(auto&s:c.s){for(int t:{s.lo-1,s.lo,s.hi,s.hi+1})if(t>0&&t<c.ticks)cuts.push_back(t);}
  std::sort(cuts.begin(),cuts.end());cuts.erase(std::unique(cuts.begin(),cuts.end()),cuts.end());cuts.erase(std::remove_if(cuts.begin(),cuts.end(),[&](int t){return t<1||t>=c.ticks;}),cuts.end());
  vector<vector<char>> snaps;
  for(int t=0;t<=c.ticks;t++){if(t)step(p,c,t);row(o,p,c,n,t,"continuous");if(std::binary_search(cuts.begin(),cuts.end(),t))snaps.push_back(save(p));}
  auto final=save(p);livs_r19_phys_destroy(p);
  p=make(c);for(int t=0;t<=c.ticks;t++){if(t)step(p,c,t);row(o,p,c,n,t,"replay");}req(save(p)==final,"replay final");livs_r19_phys_destroy(p);
  for(size_t i=0;i<cuts.size();i++){p=make(c);auto&b=snaps[i];req(!livs_r19_phys_load(p,b.data(),b.size()),"load");req(save(p)==b,"saved bytes");for(int t=cuts[i]+1;t<=c.ticks;t++){step(p,c,t);row(o,p,c,n,t,"restore-"+std::to_string(cuts[i]));}req(save(p)==final,"restore final");livs_r19_phys_destroy(p);total++;}
  std::cout<<n<<" "<<c.ticks<<" ticks "<<cuts.size()<<" cuts\n";
 }
 std::cout<<cases.size()<<" scenarios, "<<total<<" exact cuts\n";
}
