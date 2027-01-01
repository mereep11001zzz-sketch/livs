// R06 adapter only: uses frozen existing LIVS asset loader, pose(), and software Raster.
// The old --render-glb actor interface remains unchanged and rejects furniture.
#include "engine-source/engine/src/renderer.cpp"
#include <iostream>
#include <iomanip>
#include <string>
#include <set>
#include <array>
namespace livs {
using Bounds=std::array<double,6>;
Bounds bounds(const std::vector<V3>& pts) {
 Bounds a{1e100,1e100,1e100,-1e100,-1e100,-1e100};
 for(auto p:pts){double c[]={p.x,p.y,p.z};for(int i=0;i<3;++i){a[i]=std::min(a[i],c[i]);a[i+3]=std::max(a[i+3],c[i]);}}
 return a;
}
}
int main(int argc,char** argv){
 using namespace livs;
 if(argc!=4){std::cerr<<"usage: fixture_headless input.glb bounds.tsv frame.ppm\n";return 2;}
 Figure f;std::string e;
 if(!load_glb(argv[1],f,e)){std::cerr<<e<<"\n";return 1;}
 if(f.skin_vertices||f.joints||f.motion_joints){std::cerr<<"Static fixture only\n";return 3;}
 const auto p=pose(f,0), moved=pose(f,0.73);
 if(p.size()!=f.parts.size()||p.size()!=moved.size()){std::cerr<<"pose shape mismatch\n";return 4;}
 std::ofstream t(argv[2]);t<<std::setprecision(17)<<"node\tx0\ty0\tz0\tx1\ty1\tz1\ttriangles\n";
 Bounds all{1e100,1e100,1e100,-1e100,-1e100,-1e100};
 for(size_t i=0;i<f.parts.size();++i){
  auto const& part=f.parts[i];
  if(p[i].empty()||p[i].size()!=moved[i].size())return 5;
  for(size_t j=0;j<p[i].size();++j)if(p[i][j].x!=moved[i][j].x||p[i][j].y!=moved[i][j].y||p[i][j].z!=moved[i][j].z)return 6;
  auto b=bounds(p[i]);auto name=f.nodes[part.node].name;
  t<<name;for(int j=0;j<6;++j)t<<"\t"<<b[j];t<<"\t"<<part.triangles.size()<<"\n";
  for(int j=0;j<3;++j){all[j]=std::min(all[j],b[j]);all[j+3]=std::max(all[j+3],b[j+3]);}
 }
 t.close(); if(!t)return 7;
 Raster r; r.zoom=2.6;
 const double cx=(all[0]+all[3])/2,cz=(all[2]+all[5])/2;
 // Room floor visualization only, not authored geometry or physics.
 r.quad({-2.5,-.002,-2.5},{2.5,-.002,-2.5},{2.5,-.002,2.5},{-2.5,-.002,2.5},0x637b65u);
 for(size_t i=0;i<f.parts.size();++i)for(const auto& tri:f.parts[i].triangles){
  auto shift=[&](V3 v){v.x-=cx;v.z-=cz;return v;};
  const auto a=shift(p[i][tri.corners[0]]),b=shift(p[i][tri.corners[1]]),c=shift(p[i][tri.corners[2]]);
  const V3 u{b.x-a.x,b.y-a.y,b.z-a.z},v{c.x-a.x,c.y-a.y,c.z-a.z};
  const V3 n{u.y*v.z-u.z*v.y,u.z*v.x-u.x*v.z,u.x*v.y-u.y*v.x};
  const double len=std::sqrt(n.x*n.x+n.y*n.y+n.z*n.z);
  if(!std::isfinite(len)||len<1e-12)continue;
  const double light=.55+.45*std::clamp((n.x*.36+n.y*.8+n.z*.48)/len,0.0,1.0);
  unsigned color=0;
  for(int bit=16;bit>=0;bit-=8)color=(color<<8u)|static_cast<unsigned>(((tri.color>>bit)&255u)*light);
  r.tri(a,b,c,color);
 }
 if(!write_ppm(r.pixels,argv[3]))return 8;
 std::cout<<"static_fixture parts="<<f.parts.size()<<" triangles="<<f.triangles<<" static_pose=exact\n";return 0;
}
