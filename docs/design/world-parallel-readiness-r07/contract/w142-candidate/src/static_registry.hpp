#pragma once
#include <set>
#include <array>
namespace block {
using I3=std::array<int,3>;
struct RegisteredPart {
 std::string id,entity,role; I3 lo,hi; size_t mesh_index=0;
};
bool fixtureId(const std::string& v){
 return !v.empty()&&v.size()<=160&&std::all_of(v.begin(),v.end(),[](unsigned char c){return std::isalnum(c)||c=='_'||c=='-'||c==':'||c=='/'||c=='.';});
}
struct StaticRegistry {
 std::string layout,pin,manifestDigest; I3 origin{};
 std::array<int,4> room{}; // local xz after explicit world-origin conversion
 Figure asset; std::vector<std::vector<V3>> posed;
 std::map<std::string,RegisteredPart> records;
 StaticRegistry(const std::string& glb,const std::string& manifest){
  auto raw=read(manifest);if(raw.size()>1'000'000)throw std::runtime_error("manifest size");
  manifestDigest=sha256_bytes(raw);std::istringstream stream(raw);std::string line;
  auto next=[&](){if(!std::getline(stream,line))throw std::runtime_error("truncated registry input");return words(line);};
  auto mm=[](const std::string& s){return integer(s,-500000000,500000000);};
  auto t=next();if(t!=std::vector<std::string>{"LIVS_STATIC_FIXTURE_V1"})throw std::runtime_error("fixture version");
  t=next();if(t.size()!=6||t[0]!="LAYOUT"||!fixtureId(t[1])||t[2]!="ORIGIN")throw std::runtime_error("fixture layout/origin");
  layout=t[1];for(int j=0;j<3;j++)origin[j]=mm(t[3+j]);
  t=next();if(t.size()!=5||t[0]!="ROOM")throw std::runtime_error("fixture room");
  for(int j=0;j<4;j++)room[j]=mm(t[j+1])-origin[(j%2)*2];
  if(room[0]>=room[2]||room[1]>=room[3]||room[2]-room[0]>100000||room[3]-room[1]>100000)throw std::runtime_error("fixture room invalid");
  t=next();if(t.size()!=2||t[0]!="ASSET"||sha256_file(glb)!=t[1])throw std::runtime_error("fixture asset hash mismatch");
  pin=t[1];std::string err;
  if(!load_glb(glb,asset,err))throw std::runtime_error("fixture native load failed: "+err);
  if(asset.joints||asset.parts.empty()||asset.parts.size()>10000)throw std::runtime_error("fixture static asset required");
  posed=pose(asset,0.);if(posed.size()!=asset.parts.size())throw std::runtime_error("fixture pose shape");
  std::map<std::string,size_t> mesh;
  for(size_t i=0;i<asset.parts.size();++i){
   const auto& node=asset.nodes.at(asset.parts[i].node);if(node.parent<0)throw std::runtime_error("fixture missing parent");
   if(!mesh.emplace(node.name,i).second)throw std::runtime_error("duplicate fixture mesh node");
  }
  while(std::getline(stream,line)){
   t=words(line);if(t.empty())throw std::runtime_error("blank fixture part row");
   if(t.size()!=9||t[0]!="PART"||!fixtureId(t[1])||!mesh.count(t[1])||(t[8]!="SOLID"&&t[8]!="DIAGNOSTIC"))throw std::runtime_error("fixture part identity/role");
   RegisteredPart part{t[1],asset.nodes.at(asset.nodes.at(asset.parts[mesh.at(t[1])].node).parent).name,t[8],{},{},mesh.at(t[1])};
   const auto slash=part.id.rfind('/');
   if(slash==std::string::npos||part.id.substr(0,slash)!=part.entity)throw std::runtime_error("fixture entity/part hierarchy mismatch");
   const bool diagnostic=part.id.find(":diagnostic/")!=std::string::npos;
   if(diagnostic!=(part.role=="DIAGNOSTIC"))throw std::runtime_error("fixture role mismatch");
   for(int j=0;j<3;j++){part.lo[j]=mm(t[2+j]);part.hi[j]=mm(t[5+j]);if(part.lo[j]>=part.hi[j])throw std::runtime_error("fixture bounds ordering");}
   if(part.lo[0]<room[0]||part.lo[2]<room[1]||part.hi[0]>room[2]||part.hi[2]>room[3]||part.lo[1]<-1)throw std::runtime_error("fixture outside room");
   std::array<double,3> low{1e30,1e30,1e30},high{-1e30,-1e30,-1e30};
   if(posed[part.mesh_index].empty())throw std::runtime_error("empty fixture mesh");
   for(auto v:posed[part.mesh_index]){double a[3]={v.x*1000,v.y*1000,v.z*1000};for(int j=0;j<3;j++){if(!std::isfinite(a[j]))throw std::runtime_error("invalid fixture coordinate");low[j]=std::min(low[j],a[j]);high[j]=std::max(high[j],a[j]);}}
   // Strict enclosure modulo single-precision GLB import (0.001 mm).
   // Accept at most one mm quantization; no inflated or translated proxy.
   for(int j=0;j<3;j++)if(low[j]<part.lo[j]-.001||high[j]>part.hi[j]+.001||low[j]-part.lo[j]>1.001||part.hi[j]-high[j]>1.001)throw std::runtime_error("fixture native geometry/bounds mismatch "+part.id);
   if(!records.emplace(part.id,part).second)throw std::runtime_error("duplicate fixture part");
  }
  if(records.size()!=mesh.size())throw std::runtime_error("incomplete fixture registry");
 }
 std::string report()const{
  std::ostringstream o;o<<"LIVS_STATIC_FIXTURE_REGISTERED_V1\nLAYOUT\t"<<layout<<"\tORIGIN\t"<<origin[0]<<'\t'<<origin[1]<<'\t'<<origin[2]<<"\nASSET\t"<<pin<<"\nMANIFEST\t"<<manifestDigest<<"\nPART\tENTITY\tROLE\tMIN_X\tMIN_Y\tMIN_Z\tMAX_X\tMAX_Y\tMAX_Z\n";
  for(const auto& kv:records){auto& p=kv.second;o<<p.id<<'\t'<<p.entity<<'\t'<<p.role;for(int j=0;j<3;j++)o<<'\t'<<p.lo[j]+origin[j];for(int j=0;j<3;j++)o<<'\t'<<p.hi[j]+origin[j];o<<'\n';}
  return o.str();
 }
 Pixels render(const Scene& s)const{
  Raster r;r.zoom=1.5;
  r.quad({room[0]/1000.,0,room[1]/1000.},{room[2]/1000.,0,room[1]/1000.},{room[2]/1000.,0,room[3]/1000.},{room[0]/1000.,0,room[3]/1000.},0x737e89);
  for(auto& kv:records){const auto& p=kv.second;if(p.role=="DIAGNOSTIC")continue;auto k=p.mesh_index;for(auto& tri:asset.parts[k].triangles)r.tri(posed[k][tri.corners[0]],posed[k][tri.corners[1]],posed[k][tri.corners[2]],tri.color);}
  auto pt=[&](int i,int j){double t=PI*i/10,theta=2*PI*j/16;return V3{(s.player.x+radius*std::sin(t)*std::cos(theta))/1000.,(actorY+radius*std::cos(t))/1000.,(s.player.z+radius*std::sin(t)*std::sin(theta))/1000.};};
  for(int i=0;i<10;i++)for(int j=0;j<16;j++)r.quad(pt(i,j),pt(i+1,j),pt(i+1,j+1),pt(i,j+1),0x78d4c2);
  return r.pixels;
 }
};
std::vector<std::string> fixtureContacts(const StaticRegistry& r,Sphere s){
 std::vector<std::string> hits;
 if(s.x-s.r<r.room[0]||s.x+s.r>r.room[2]||s.z-s.r<r.room[1]||s.z+s.r>r.room[3])hits.push_back("room_boundary");
 for(auto& kv:r.records){const auto& p=kv.second;if(p.role!="SOLID")continue;
  double a[3]={s.x,s.y,s.z},d2=0;for(int j=0;j<3;j++){const double d=std::max({0.,p.lo[j]-a[j],a[j]-p.hi[j]});d2+=d*d;}
  if(d2<=(s.r+1.e-8)*(s.r+1.e-8))hits.push_back(p.id);
 }return hits;
}
bool fixtureWalkable(const StaticRegistry& r,Sphere s){return fixtureContacts(r,s).empty();}
std::string fixtureState(const Scene& s,const StaticRegistry& r){
 std::ostringstream o;o<<"LIVS-FIXTURE-STATE 1\n"<<r.layout<<' '<<r.pin<<' '<<r.manifestDigest<<"\n"<<s.tick<<' '<<Scene::player_id<<' '<<s.player.x<<' '<<s.player.z<<' '<<s.contactCount<<' '<<int(s.lastContact)<<'\n';return o.str();
}
Scene fixtureLoad(const std::string& raw,const StaticRegistry& r){
 Scene s;s.fixture=&r;std::istringstream in(raw);std::string line;
 auto next=[&](){if(!std::getline(in,line))throw std::runtime_error("fixture state truncated");return words(line);};
 auto t=next();if(t!=std::vector<std::string>{"LIVS-FIXTURE-STATE","1"})throw std::runtime_error("fixture state version");
 t=next();if(t!=std::vector<std::string>{r.layout,r.pin,r.manifestDigest})throw std::runtime_error("fixture save layout/registry mismatch");
 t=next();if(t.size()!=6||t[1]!=Scene::player_id)throw std::runtime_error("fixture state identity");
 s.tick=integer(t[0],0,MAX_TICK);s.player={integer(t[2],r.room[0],r.room[2]),integer(t[3],r.room[1],r.room[3])};
 s.contactCount=integer(t[4],0,MAX_TICK);s.lastContact=integer(t[5],0,1);
 if(s.contactCount>s.tick||(s.lastContact&&!s.contactCount)||!walkable(s,s.player)||fixtureState(s,r)!=raw)throw std::runtime_error("fixture state invariant/noncanonical");
 return s;
}
std::string fixtureTrace(const Scene& s,const StaticRegistry& r,const std::string& a,const std::vector<std::string>& hits){
 std::ostringstream o;o<<"{\"tick\":"<<s.tick<<",\"action\":\""<<a<<"\",\"layout\":\""<<r.layout<<"\",\"player\":["<<s.player.x<<','<<s.player.z<<"],\"player_world_mm\":["<<s.player.x+r.origin[0]<<','<<actorY+r.origin[1]<<','<<s.player.z+r.origin[2]<<"],\"contacts\":"<<s.contactCount<<",\"last_contact\":"<<(s.lastContact?"true":"false")<<",\"hits\":[";
 for(size_t i=0;i<hits.size();i++){if(i)o<<',';o<<'"'<<hits[i]<<'"';}o<<"]}";return o.str();
}
int fixtureMain(int argc,char** argv){
 try{
  if(argc!=7)throw std::runtime_error("usage: --fixture-registry GLB MANIFEST INPUT_FILE STATE|- OUT");
  StaticRegistry r(argv[2],argv[3]);Scene s;s.fixture=&r;
  bool initialized=false;
  if(std::string(argv[5])!="-"){auto raw=read(argv[5]);if(read(std::string(argv[5])+".sha256")!=sha256_bytes(raw)+"\n")throw std::runtime_error("fixture save digest mismatch");s=fixtureLoad(raw,r);initialized=true;}
  std::ifstream in(argv[4]);if(!in)throw std::runtime_error("fixture commands file");
  fs::path out=argv[6];if(fs::exists(out))throw std::runtime_error("output folder exists");fs::create_directories(out);
  std::ofstream trace(out/"trace.jsonl");if(!trace)throw std::runtime_error("fixture trace");
  bool first=false;std::string line;
  while(std::getline(in,line)){
   auto t=words(line);if(t.empty()||t[0][0]=='#')continue;
   if(!initialized){
    if(t.size()!=3||t[0]!="spawn")throw std::runtime_error("initial fixture spawn required");
    s.player={integer(t[1],r.room[0],r.room[2]),integer(t[2],r.room[1],r.room[3])};if(!walkable(s,s.player))throw std::runtime_error("fixture spawn blocked");initialized=true;
    trace<<fixtureTrace(s,r,"spawn",{})<<'\n';
   }
   else if(t[0]=="move"&&t.size()==3){s.step(integer(t[1],-1,1),integer(t[2],-1,1));trace<<fixtureTrace(s,r,"move",s.fixtureLastHits)<<'\n';}
   else if(t[0]=="wait"&&t.size()==2){for(int j=0,n=integer(t[1],1,2000);j<n;j++){s.step();trace<<fixtureTrace(s,r,"wait",{})<<'\n';}}
   else if(t[0]=="probe"&&t.size()==5){Sphere p{double(integer(t[1],-100000,100000)),double(integer(t[2],-100000,100000)),double(integer(t[3],-100000,100000)),double(integer(t[4],1,1000))};trace<<fixtureTrace(s,r,"probe",fixtureContacts(r,p))<<'\n';}
   else throw std::runtime_error("bad fixture command");
   if(!first){if(!write_ppm(r.render(s),(out/"render-first.ppm").string()))throw std::runtime_error("fixture render first");first=true;}
  }
  if(!in.eof()||!initialized)throw std::runtime_error("fixture input missing/failed");
  if(!first&&!write_ppm(r.render(s),(out/"render-first.ppm").string()))throw std::runtime_error("fixture render first");
  if(!write_ppm(r.render(s),(out/"render-last.ppm").string()))throw std::runtime_error("fixture render last");
  write(out/"registry.tsv",r.report());auto state=fixtureState(s,r);write(out/"state.txt",state);write(out/"state.txt.sha256",sha256_bytes(state)+"\n");
  trace.close();if(!trace)throw std::runtime_error("fixture trace write");
  std::cout<<fixtureTrace(s,r,"complete",{})<<"\n";return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}
}
}
