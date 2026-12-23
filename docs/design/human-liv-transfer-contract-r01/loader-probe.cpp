#include "asset.hpp"
#include <iostream>
#include <cmath>
#include <cstdint>
#include <algorithm>
int main(int argc,char** argv){
 if(argc!=2) return 2;
 livs::Figure f;std::string error;
 if(!livs::load_glb(argv[1],f,error)){std::cout<<"REJECT\t"<<error<<"\n";return 0;}
 auto a=livs::pose(f,0),b=livs::pose(f,.6);
 double max_delta=0;std::uint64_t color_sum=0;
 for(std::size_t i=0;i<a.size();++i){
  for(std::size_t j=0;j<a[i].size();++j){
   const auto x=a[i][j].x-b[i][j].x,y=a[i][j].y-b[i][j].y,z=a[i][j].z-b[i][j].z;
   max_delta=std::max(max_delta,std::sqrt(x*x+y*y+z*z));
  }
  for(auto t:f.parts[i].triangles)color_sum+=t.color;
 }
 std::cout<<"ACCEPT\t"<<f.triangles<<"\t"<<f.joints<<"\t"<<f.skin_vertices<<"\t"<<f.motion_joints<<"\t"<<max_delta<<"\t"<<color_sum<<"\n";
}
