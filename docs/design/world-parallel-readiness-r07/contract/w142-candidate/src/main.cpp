#include "asset.hpp"
#include "renderer.hpp"
#include "raster.hpp"
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <cctype>
#include <openssl/evp.h>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
using namespace livs;
namespace fs=std::filesystem;
namespace block {
constexpr double PI=3.1415926535897932384626433832795;
constexpr int radius=150, actorY=700, errandStart=120, peerTarget=4200;
constexpr int floor_min_x=-1500,floor_max_x=5000,floor_min_z=-2000,floor_max_z=2500;
constexpr const char* ID[2]={"object:w141-fx01-A","object:w141-fx01-B"};
constexpr const char* OWNER[2]={"aya","sora"};
constexpr const char* PIN="55405bf51596f536e8d10d1feb876ea454d08bc05eb7ef7cf1aec0964be1d217";
constexpr int HX[2]={0,3000};
constexpr std::uint64_t MAX_TICK=10000000;
struct Sphere { double x,y,z,r; };
struct Actor { int x,z; };
struct Door { int angle=0; unsigned rev=0; };
struct Request { std::string command,result; };
struct Hit { bool hit=false, uncertain=false; };
struct StaticRegistry;
bool fixtureWalkable(const StaticRegistry&,Sphere);
std::vector<std::string> fixtureContacts(const StaticRegistry&,Sphere);
struct Scene {
  std::uint64_t tick=0; Actor player{-1000,1100},peer{-1000,1800};
  Door doors[2]; int plan=0,arrivals=0; unsigned contactCount=0;
  bool lastContact=false;
  const StaticRegistry* fixture=nullptr;
  std::vector<std::string> fixtureLastHits;
  std::map<std::string,Request> requests;
  static constexpr const char* player_id="liv:w131-aya";
  static constexpr const char* peer_id="liv:w131-ren";
  void step(int dx=0,int dz=0);
  std::string save() const;
  static Scene load(const std::string&);
};
double rad(double d) { return d*PI/180.0; }
double dist(double angle,int n,Sphere p,double height=2050) {
 double a=rad(angle),c=std::cos(a),s=std::sin(a);
 double x=p.x-HX[n],z=p.z,u=c*x-s*z,v=s*x+c*z;
 return std::sqrt(std::pow(std::max({0.0,-u,u-950}),2)+
                  std::pow(std::max({0.0,-p.y,p.y-height}),2)+
                  std::pow(std::max({0.0,-20-v,v-20}),2));
}
Hit sweepRec(double a,double b,int n,Sphere p,int level) {
 const double m=(a+b)/2,d0=dist(a,n,p),dm=dist(m,n,p),d1=dist(b,n,p);
 if(std::min({d0,dm,d1})<=p.r+1e-8) return {true,false};
 // Hausdorff bound: any leaf point within R*delta radians of midpoint leaf.
 if(dm-std::hypot(950.0,20.0)*rad((b-a)/2)>p.r+1e-8) return {false,false};
 if(level==24) return {true,true}; // fail closed; unknown != proved contact
 Hit left=sweepRec(a,m,n,p,level+1);
 if(left.hit) return left;
 return sweepRec(m,b,n,p,level+1);
}
Hit sweep(int a,int b,int n,Sphere p) {return sweepRec(std::min(a,b),std::max(a,b),n,p,0);}
Sphere actorSphere(Actor a){return {double(a.x),actorY,double(a.z),radius};}
bool walkable(const Scene& sc,Actor a){
 if(sc.fixture)return fixtureWalkable(*sc.fixture,actorSphere(a));
 if(a.x-radius<floor_min_x||a.x+radius>floor_max_x||a.z-radius<floor_min_z||a.z+radius>floor_max_z) return false;
 for(int n=0;n<2;n++)if(dist(sc.doors[n].angle,n,actorSphere(a))<=radius+1e-8)return false;
 return true;
}
bool move(Scene& s,Actor& a,int dx,int dz){
 // Fixed step 50 mm (diagonal 35 mm) split into ≤1 mm increments;
 // radius inflation by 1 mm ensures conservative continuous check.
 int n=std::max(std::abs(dx),std::abs(dz)); if(!n)return true;
 Actor old=a,prev=a;
 for(int i=1;i<=n;i++){
   Actor next{old.x+dx*i/n,old.z+dz*i/n};
   if(!walkable(s,next)) {if(s.fixture)s.fixtureLastHits=fixtureContacts(*s.fixture,actorSphere(next));return false;}
   Sphere p=actorSphere(next);p.r+=std::sqrt(2.0);
   if(s.fixture){auto hits=fixtureContacts(*s.fixture,p);if(!hits.empty()){s.fixtureLastHits=hits;return false;}}
   else for(int j=0;j<2;j++)if(dist(s.doors[j].angle,j,p)<=p.r+1e-8)return false;
   prev=next;
 }
 a=prev;return true;
}
void Scene::step(int dx,int dz){
 if(tick>=MAX_TICK)throw std::runtime_error("tick limit");
 tick++;
 fixtureLastHits.clear();
 int speed=(dx&&dz)?35:50;lastContact=!move(*this,player,dx*speed,dz*speed);
 if(lastContact)contactCount++;
 if(fixture)return; // isolated room zone; old errand remains only in original block
 if(tick>=errandStart&&plan==0)plan=1;
 if(plan==1){
   if(!move(*this,peer,std::min(50,peerTarget-peer.x),0)){lastContact=true;contactCount++;}
   if(peer.x==peerTarget){plan=2;arrivals++;}
 }
}
bool token(const std::string& s){return !s.empty()&&s.size()<=80&&std::all_of(s.begin(),s.end(),[](unsigned char c){return std::isalnum(c)||c=='_'||c=='-'||c==':';});}
int integer(const std::string& s,int lo,int hi){
 if(s.empty()||s.size()>11)throw std::runtime_error("bad integer");
 size_t j=0;long x=std::stol(s,&j);if(j!=s.size()||std::to_string(x)!=s||x<lo||x>hi)throw std::runtime_error("integer out of range");
 return static_cast<int>(x);
}
std::vector<std::string> words(const std::string& line){
 if(line.size()>512)throw std::runtime_error("line too long");
 std::istringstream i(line);std::vector<std::string> t;std::string w;while(i>>w)t.push_back(w);return t;
}
std::string Scene::save() const {
 std::ostringstream o;o<<"LIVS-BLOCK 1\n"<<PIN<<"\n";
 o<<tick<<' '<<player_id<<' '<<player.x<<' '<<player.z<<' '<<peer_id<<' '<<peer.x<<' '<<peer.z<<' '<<plan<<' '<<arrivals<<' '<<contactCount<<' '<<int(lastContact)<<'\n';
 for(int i=0;i<2;i++)o<<ID[i]<<' '<<HX[i]<<" 0 "<<doors[i].angle<<' '<<doors[i].rev<<' '<<OWNER[i]<<" ren\n";
 o<<requests.size()<<'\n';
 for(const auto& kv:requests)o<<kv.first<<' '<<kv.second.command<<' '<<kv.second.result<<'\n';
 return o.str();
}
Scene Scene::load(const std::string& raw){
 std::istringstream i(raw);std::string v;Scene s;
 auto line=[&](){if(!std::getline(i,v))throw std::runtime_error("truncated state");return words(v);};
 auto x=line();if(x!=std::vector<std::string>{"LIVS-BLOCK","1"})throw std::runtime_error("version");
 x=line();if(x!=std::vector<std::string>{PIN})throw std::runtime_error("asset pin");
 x=line();if(x.size()!=11||x[1]!=player_id||x[4]!=peer_id)throw std::runtime_error("actor IDs");
 s.tick=integer(x[0],0,MAX_TICK);s.player={integer(x[2],floor_min_x,floor_max_x),integer(x[3],floor_min_z,floor_max_z)};
 s.peer={integer(x[5],-1000,peerTarget),integer(x[6],1800,1800)};
 s.plan=integer(x[7],0,2);s.arrivals=integer(x[8],0,1);s.contactCount=integer(x[9],0,MAX_TICK*2);s.lastContact=integer(x[10],0,1)!=0;
 for(int n=0;n<2;n++){x=line();if(x.size()!=7||x[0]!=ID[n]||x[1]!=std::to_string(HX[n])||x[2]!="0"||x[5]!=OWNER[n]||x[6]!="ren")throw std::runtime_error("door identity");
 s.doors[n].angle=integer(x[3],0,90);s.doors[n].rev=integer(x[4],0,MAX_TICK);}
 x=line();if(x.size()!=1)throw std::runtime_error("request count");
 int n=integer(x[0],0,100000);if(static_cast<std::uint64_t>(n)>s.tick)throw std::runtime_error("more requests than ticks");
 for(int k=0;k<n;k++){x=line();if(x.size()!=3||!token(x[0])||!token(x[1])||!token(x[2])||!s.requests.emplace(x[0],Request{x[1],x[2]}).second)throw std::runtime_error("request state");}
 std::map<unsigned,int> accepted[2];
 for(const auto& kv:s.requests){
  const auto& req=kv.second;auto fields=req.command;std::replace(fields.begin(),fields.end(),':',' ');auto a=words(fields);
  if(a.size()!=4||(a[0]!="A"&&a[0]!="B")||!token(a[2]))throw std::runtime_error("request command");
  int j=a[0]=="B",ang=integer(a[1],0,90),rev=integer(a[3],0,MAX_TICK);
  if(req.result=="accepted_changed"){
   if((a[2]!=OWNER[j]&&a[2]!="ren")||!accepted[j].emplace(rev,ang).second)throw std::runtime_error("request transition");
  }else if(req.result!="accepted_nochange"&&req.result!="denied_permission"&&req.result!="denied_revision"&&req.result!="denied_contact"&&req.result!="denied_uncertain")throw std::runtime_error("request result");
 }
 for(int j=0;j<2;j++){
  unsigned revision=0;int angle=0;
  for(auto kv:accepted[j]){
   if(kv.first!=revision||kv.second==angle)throw std::runtime_error("revision chain");
   revision++;angle=kv.second;
  }
  if(revision!=s.doors[j].rev||angle!=s.doors[j].angle)throw std::runtime_error("door state not justified by accepted transitions");
 }
 if(s.save()!=raw||!walkable(s,s.player)||!walkable(s,s.peer)||s.arrivals!=(s.plan==2?1:0)||s.peer.x!=std::min(peerTarget,-1000+int(s.tick<errandStart?0:std::min<std::uint64_t>(s.tick-errandStart+1,104))*50)||s.plan!=(s.tick<errandStart?0:(s.peer.x==peerTarget?2:1)))
 throw std::runtime_error("state invariant/noncanonical");
 return s;
}
std::string doorAction(Scene& s,int n,int a,const std::string& req,const std::string& actor,int expected){
 auto command=std::string(n?"B":"A")+":"+std::to_string(a)+":"+actor+":"+std::to_string(expected);
 auto existing=s.requests.find(req);if(existing!=s.requests.end())return existing->second.command==command?"duplicate_"+existing->second.result:"denied_request_conflict";
 std::string result;
 auto& d=s.doors[n];
 if(actor!=OWNER[n]&&actor!="ren")result="denied_permission";
 else if(expected!=int(d.rev))result="denied_revision";
 else if(a==d.angle)result="accepted_nochange";
 else {
  Hit p=sweep(d.angle,a,n,actorSphere(s.player)),q=sweep(d.angle,a,n,actorSphere(s.peer));
  if(p.hit||q.hit)result=(p.uncertain||q.uncertain)?"denied_uncertain":"denied_contact";
  else{d.angle=a;d.rev++;result="accepted_changed";}
 }
 s.requests[req]={command,result};return result;
}
std::string sha256_bytes(const std::string& bytes){
 unsigned char digest[EVP_MAX_MD_SIZE]{};unsigned n=0;
 if(EVP_Digest(bytes.data(),bytes.size(),digest,&n,EVP_sha256(),nullptr)!=1||n!=32)throw std::runtime_error("SHA256");
 std::ostringstream o;o<<std::hex<<std::setfill('0');
 for(unsigned k=0;k<n;k++)o<<std::setw(2)<<unsigned(digest[k]);
 return o.str();
}
std::string sha256_file(const std::string& path){
 std::ifstream f(path,std::ios::binary|std::ios::ate);auto size=f.tellg();
 if(!f||size<20||size>32*1024*1024)throw std::runtime_error("file size");
 std::string bytes(static_cast<size_t>(size),'\0');f.seekg(0);if(!f.read(bytes.data(),size))throw std::runtime_error("file read");
 return sha256_bytes(bytes);
}
struct Geometry {
 Figure asset;
 int hinge[2]{-1,-1},part[2]{-1,-1};
 Geometry(const std::string& path){
  if(sha256_file(path)!=PIN)throw std::runtime_error("asset byte identity mismatch");
  std::string error;if(!load_glb(path,asset,error))throw std::runtime_error(error);
  if(asset.nodes.size()!=8||asset.parts.size()!=2||asset.joints!=0)throw std::runtime_error("asset shape mismatch");
  for(int n=0;n<2;n++){
   std::string base=n?"FX01-B":"FX01-A";int root=-1,latch=-1;
   for(size_t k=0;k<asset.nodes.size();k++){const auto& name=asset.nodes[k].name;
    if(name==base+"-hinge")hinge[n]=int(k);
    if(name==base)root=int(k);
    if(name==base+"-latch")latch=int(k);}
   if(hinge[n]<0||root<0||latch<0||asset.nodes[hinge[n]].parent!=root||asset.nodes[latch].parent!=hinge[n]||asset.nodes[root].parent!=-1)throw std::runtime_error("asset hierarchy");
   if(std::abs(asset.nodes[root].bind.values[12]-HX[n]/1000.)>1e-6)throw std::runtime_error("origin mismatch");
   for(size_t k=0;k<asset.parts.size();k++)if(asset.nodes[asset.parts[k].node].name==base+"-leaf")part[n]=int(k);
   if(part[n]<0||asset.nodes[asset.parts[part[n]].node].parent!=hinge[n])throw std::runtime_error("leaf mismatch");
   auto& mesh=asset.parts[part[n]];
   double lo[3]={1e9,1e9,1e9},hi[3]={-1e9,-1e9,-1e9};
   for(const auto& v:mesh.vertices){double p[3]={v.position.x,v.position.y,v.position.z};for(int j=0;j<3;j++){lo[j]=std::min(lo[j],p[j]);hi[j]=std::max(hi[j],p[j]);}}
   double l[3]={0,0,-.02},h[3]={.95,2.05,.02};
   for(int j=0;j<3;j++)if(std::abs(lo[j]-l[j])>1e-6||std::abs(hi[j]-h[j])>1e-6)throw std::runtime_error("collider/mesh extent mismatch");
  }
 }
 std::vector<std::vector<V3>> mesh(const Scene& s) const {
  auto f=asset;
  for(int n=0;n<2;n++){
   double a=rad(s.doors[n].angle);float c=std::cos(a),si=std::sin(a);auto& m=f.nodes[hinge[n]].bind.values;
   m={c,0,-si,0,0,1,0,0,si,0,c,0,0,0,0,1};}
  return pose(f,0.); // legacy loader pose at zero; no actor swing or root adjustment
 }
 double maxCornerError(const Scene& s,int n,const std::vector<std::vector<V3>>& points) const{
  double err=0,a=rad(s.doors[n].angle),c=std::cos(a),si=std::sin(a);
  std::vector<V3> corners;
  for(double x:{0.,.95})for(double y:{0.,2.05})for(double z:{-.02,.02})corners.push_back({HX[n]/1000.+c*x+si*z,y,-si*x+c*z});
  const auto& p=points[part[n]];
  auto nearest=[](V3 x,const std::vector<V3>& v){double m=1e9;for(V3 y:v)m=std::min(m,std::sqrt(std::pow(x.x-y.x,2)+std::pow(x.y-y.y,2)+std::pow(x.z-y.z,2)));return m;};
  for(auto v:p)err=std::max(err,nearest(v,corners));
  for(auto v:corners)err=std::max(err,nearest(v,p));
  return err;
 }
 Pixels render(const Scene& s,int detail)const{
  Raster r;r.zoom=1.35;
  for(int z=-2;z<3;z++)for(int x=-2;x<5;x++){
    double x0=std::max(x*1.,-1.5),z1=std::min(z+1.,2.5);
    unsigned tone=detail?(((x+z)%2)?0x737e89u:0x83909au):0x747f89u;
    r.quad({x0,0,double(z)},{double(x+1),0,double(z)},{double(x+1),0,z1},{x0,0,z1},tone);}
  auto p=mesh(s);
  for(int n=0;n<2;n++){
    const auto k=part[n];
    if(maxCornerError(s,n,p)>1e-6)throw std::runtime_error("mesh and collider differ");
    for(const auto& tri:asset.parts[k].triangles){
      auto a=p[k][tri.corners[0]],b=p[k][tri.corners[1]],c=p[k][tri.corners[2]];
      V3 u{b.x-a.x,b.y-a.y,b.z-a.z},v{c.x-a.x,c.y-a.y,c.z-a.z};V3 norm{u.y*v.z-u.z*v.y,u.z*v.x-u.x*v.z,u.x*v.y-u.y*v.x};
      double len=std::hypot(std::hypot(norm.x,norm.y),norm.z);if(len<1e-10)continue;
      double light=detail?.55+.45*std::clamp((norm.x*.36+norm.y*.8+norm.z*.48)/len,0.,1.):1.;
      unsigned col=0;for(int bits=16;bits>=0;bits-=8)col=(col<<8)|unsigned(((tri.color>>bits)&255u)*light);
      r.tri(a,b,c,col);
    }
  }
  auto draw_sphere=[&](Actor a,unsigned color){
   constexpr int rings=10,sectors=16;
   auto pt=[&](int i,int j){double t=PI*i/rings,theta=2*PI*j/sectors;return V3{(a.x+radius*std::sin(t)*std::cos(theta))/1000.,(actorY+radius*std::cos(t))/1000.,(a.z+radius*std::sin(t)*std::sin(theta))/1000.};};
   for(int i=0;i<rings;i++)for(int j=0;j<sectors;j++)r.quad(pt(i,j),pt(i+1,j),pt(i+1,j+1),pt(i,j+1),color);
  };
  draw_sphere(s.player,0x78d4c2);draw_sphere(s.peer,0xe8b059);
  return r.pixels;
 }
};
std::string read(const fs::path& path){std::ifstream i(path,std::ios::binary);if(!i)throw std::runtime_error("read "+path.string());std::ostringstream o;o<<i.rdbuf();return o.str();}
void write(const fs::path& path,const std::string& value){std::ofstream o(path,std::ios::binary|std::ios::trunc);o<<value;o.close();if(!o)throw std::runtime_error("write");}
std::string snap(const Scene& s,const std::string& action,const std::string& result){
 std::ostringstream o;o<<"{\"tick\":"<<s.tick<<",\"action\":\""<<action<<"\",\"result\":\""<<result<<"\",\"A\":{\"id\":\""<<ID[0]<<"\",\"angle\":"<<s.doors[0].angle<<",\"revision\":"<<s.doors[0].rev<<"},\"B\":{\"id\":\""<<ID[1]<<"\",\"angle\":"<<s.doors[1].angle<<",\"revision\":"<<s.doors[1].rev<<"},\"player\":["<<s.player.x<<','<<s.player.z<<"],\"peer\":["<<s.peer.x<<','<<s.peer.z<<"],\"peer_id\":\""<<Scene::peer_id<<"\",\"plan\":"<<s.plan<<",\"arrivals\":"<<s.arrivals<<",\"contacts\":"<<s.contactCount<<",\"last_contact\":"<<(s.lastContact?"true":"false")<<"}";
 return o.str();
}
int doorIndex(const std::string& s){if(s=="A")return 0;if(s=="B")return 1;throw std::runtime_error("unknown door");}
struct Dispatcher {
 Scene world;const Geometry& geom;int cadence,detail;std::uint64_t frames=0;std::ofstream trace;
 Dispatcher(Scene s,const Geometry& g,int c,int d,const fs::path& out):world(s),geom(g),cadence(c),detail(d),trace(out/"trace.jsonl"){if(!trace)throw std::runtime_error("trace");}
 void record(const std::string& command,const std::string& result){
  auto row=snap(world,command,result);trace<<row<<'\n';if(!trace)throw std::runtime_error("trace write");
 }
 void step(int dx=0,int dz=0,const std::string& a="wait",const std::string& result="ok"){
  world.step(dx,dz);record(a,result);
  // Synthetic render cadence: 60/120 distinct CPU draws per 60 ticks, not real FPS.
  for(int i=0;i<cadence/60;i++){auto p=geom.render(world,detail);frames++;volatile auto pixel=p[333];(void)pixel;}
 }
 void dispatch(const std::string& line){
  auto t=words(line);if(t.empty()||t[0][0]=='#')return;
  if(t[0]=="wait"&&t.size()==2){int n=integer(t[1],1,2000);for(int j=0;j<n;j++)step();return;}
  if(t[0]=="move"&&t.size()==3){int dx=integer(t[1],-1,1),dz=integer(t[2],-1,1);step(dx,dz,"move");return;}
  if(t[0]=="door"&&t.size()==6){int n=doorIndex(t[1]),a=integer(t[2],0,90),rev=integer(t[5],0,MAX_TICK);
   if(!token(t[3])||!token(t[4])||t[4].find(':')!=std::string::npos)throw std::runtime_error("bad request or actor");
   auto result=doorAction(world,n,a,t[3],t[4],rev);step(0,0,"door_"+t[1],result);return;}
  if(t[0]=="probe"&&t.size()==6){int n=doorIndex(t[1]);Sphere p{double(integer(t[2],-10000,10000)),double(integer(t[3],-10000,10000)),double(integer(t[4],-10000,10000)),double(integer(t[5],1,1000))};
   bool contact=dist(world.doors[n].angle,n,p)<=p.r+1e-8;step(0,0,"probe_"+t[1],contact?"contact":"clear");return;}
  if(t[0]=="sweep"&&t.size()==7){int n=doorIndex(t[1]),a=integer(t[2],0,90);Sphere p{double(integer(t[3],-10000,10000)),double(integer(t[4],-10000,10000)),double(integer(t[5],-10000,10000)),double(integer(t[6],1,1000))};
   Hit hit=sweep(world.doors[n].angle,a,n,p);step(0,0,"sweep_"+t[1],hit.uncertain?"uncertain":(hit.hit?"contact":"clear"));return;}
  throw std::runtime_error("bad command: "+t[0]);
 }
};
void geometryReport(const Geometry& g,const Scene& s,const fs::path& out){
 std::ostringstream o;o<<std::setprecision(12)<<"{\"asset_pin\":\""<<PIN<<"\",\"tick\":"<<s.tick<<",\"source_triangles\":"<<g.asset.triangles<<",\"angles\":[";
 for(int an:{0,37,90}){if(an)o<<',';Scene q=s;q.doors[0].angle=an;q.doors[1].angle=an;auto p=g.mesh(q);double ea=g.maxCornerError(q,0,p),eb=g.maxCornerError(q,1,p);Sphere high{475*std::cos(rad(an)),2035,-475*std::sin(rad(an)),5};
  if(ea>1e-6||eb>1e-6||dist(an,0,high,2020)<=5||dist(an,0,high,2050)>5)throw std::runtime_error("geometry regression");
  o<<"{\"angle\":"<<an<<",\"A_corner_error_m\":"<<ea<<",\"B_corner_error_m\":"<<eb<<",\"short_2020_contact\":false,\"aligned_2050_contact\":true}";}
 o<<"],\"final_state_mesh\":[";auto p=g.mesh(s);
 for(int n=0;n<2;n++){if(n)o<<',';o<<"{\"id\":\""<<ID[n]<<"\",\"angle\":"<<s.doors[n].angle<<",\"corner_error_m\":"<<g.maxCornerError(s,n,p)<<"}";}
 o<<"]}\n";write(out/"geometry.json",o.str());
}
}

#include "static_registry.hpp"
int main(int argc,char** argv){
 if(argc>=2&&std::string(argv[1])=="--fixture-registry")return block::fixtureMain(argc,argv);
 using namespace block;
 try{
  if(argc!=8||(std::string(argv[2])!="--run"&&std::string(argv[2])!="--input"))throw std::runtime_error("usage: livs_block FX01.glb --run FILE|--input - STATE|- OUT 0|60|120 0|1");
  int c=integer(argv[6],0,120),d=integer(argv[7],0,1);if(c!=0&&c!=60&&c!=120)throw std::runtime_error("invalid cadence");
  Geometry g(argv[1]);Scene s;
  if(std::string(argv[4])!="-"){
   auto raw=read(argv[4]);if(read(std::string(argv[4])+".sha256")!=sha256_bytes(raw)+"\n")throw std::runtime_error("save digest mismatch");
   s=Scene::load(raw);
  }
  fs::path out=argv[5];if(fs::exists(out))throw std::runtime_error("output folder exists");fs::create_directories(out);
  Dispatcher dp(s,g,c,d,out);
  if(!write_ppm(g.render(s,d),(out/"render-first.ppm").string()))throw std::runtime_error("render first");
  write(out/"render-first.json",snap(s,"render","first")+"\n");
  std::ifstream file;std::istream* in=&std::cin;
  if(std::string(argv[2])=="--run"){file.open(argv[3]);if(!file)throw std::runtime_error("commands file");in=&file;}
  else if(std::string(argv[3])!="-") throw std::runtime_error("input mode requires -");
  std::string line;
  while(std::getline(*in,line)){dp.dispatch(line);if(in==&std::cin){std::cout<<snap(dp.world,"input","processed")<<std::endl;}}
  if(!in->eof())throw std::runtime_error("input read");
  if(!write_ppm(g.render(dp.world,d),(out/"render-last.ppm").string()))throw std::runtime_error("render last");
  write(out/"render-last.json",snap(dp.world,"render","last")+"\n");
  geometryReport(g,dp.world,out);
  auto saved=dp.world.save();write(out/"state.txt",saved);write(out/"state.txt.sha256",sha256_bytes(saved)+"\n");
  write(out/"run.json","{\"synthetic_cadence\":"+std::to_string(c)+",\"synthetic_draw_calls\":"+std::to_string(dp.frames)+",\"detail\":"+std::to_string(d)+",\"start_tick\":"+std::to_string(s.tick)+",\"end_tick\":"+std::to_string(dp.world.tick)+"}\n");
  std::cout<<snap(dp.world,"complete","ok")<<"\n";return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}
}
