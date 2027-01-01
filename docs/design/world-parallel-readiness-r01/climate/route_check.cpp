// Independent topological accumulation replay, not a hydrodynamics model.
// Inputs use fixed existing geographic drainage indices, binary little endian.
// Validates all land edges + outlet continuity; rejects missing or cyclic routes.
#include <cstdint>
#include <iostream>
#include <fstream>
#include <vector>
#include <cmath>
#include <iomanip>
#include <stdexcept>
#include <limits>
#include <unordered_set>
using std::vector;
template<class T> void read(std::ifstream& f, T* x,std::size_t n) {
 f.read(reinterpret_cast<char*>(x),sizeof(T)*n);
 if(!f) throw std::runtime_error("truncated input");
}
int main(int argc,char** argv){
 try {
  if (argc!=3) throw std::runtime_error("usage route_check input output");
  std::ifstream f(argv[1],std::ios::binary);std::ofstream o(argv[2],std::ios::binary);
  if(!f||!o)throw std::runtime_error("input/output file");
  int32_t n,k;read(f,&n,1);read(f,&k,1);
  if(n<=0||n>5000000||k<=0||k>12)throw std::runtime_error("size bounds");
  vector<uint8_t> land(n);vector<int32_t> next(n),out(n),indeg(n),order;
  read(f,land.data(),n);read(f,next.data(),n);read(f,out.data(),n);
  int land_count=0, nterm=0;std::unordered_set<int32_t> outlet_ids;
  for(int i=0;i<n;++i){
   if(!land[i]) continue;
   ++land_count;
   if(out[i]<=0)throw std::runtime_error("invalid outlet label");
   int j=next[i];
   if(j<0){++nterm;outlet_ids.insert(out[i]);continue;}
   if(j>=n||!land[j])throw std::runtime_error("invalid next cell");
   if(out[i]!=out[j])throw std::runtime_error("inconsistent downstream outlet");
   ++indeg[j];
  }
  order.reserve(land_count);
  for(int i=0;i<n;++i)if(land[i]&&indeg[i]==0)order.push_back(i);
  for(size_t t=0;t<order.size();++t){int j=next[order[t]];if(j>=0&&--indeg[j]==0)order.push_back(j);}
  if((int)order.size()!=land_count)throw std::runtime_error("cycle");
  vector<double> volume(n);
  std::cout<<"topology "<<land_count<<" "<<nterm<<" "<<outlet_ids.size()<<" "<<order.size()<<"\n";
  for(int m=0;m<k;++m){
   read(f,volume.data(),n);long double src=0, terminal=0;
   for(int i=0;i<n;++i){if(!std::isfinite(volume[i])||volume[i]<0||(!land[i]&&volume[i]!=0))throw std::runtime_error("invalid water field");src+=volume[i];}
   for(int i:order){int j=next[i];if(j>=0)volume[j]+=volume[i];else terminal+=volume[i];}
   std::cout<<std::setprecision(17)<<"water "<<m<<" "<<double(src)<<" "<<double(terminal)<<" "<<double(terminal-src)<<"\n";
   o.write(reinterpret_cast<const char*>(volume.data()),sizeof(double)*n);if(!o)throw std::runtime_error("output error");
  }
  char trailing;if(f.get(trailing))throw std::runtime_error("unexpected extra bytes");
 } catch(const std::exception& e) {std::cerr<<e.what()<<"\n";return 2;}
}
