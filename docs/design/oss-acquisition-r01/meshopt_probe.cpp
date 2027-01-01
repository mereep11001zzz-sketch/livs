#include "meshoptimizer.h"
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdio>
#include <vector>
int main(){
    const unsigned in[]={0,1,2,2,1,3,2,3,4,4,3,5,4,5,6,6,5,7};
    std::vector<unsigned> out(18);
    meshopt_optimizeVertexCache(out.data(),in,18,8);
    std::vector<std::array<unsigned,3>> a,b;
    for(size_t i=0;i<18;i+=3){a.push_back({in[i],in[i+1],in[i+2]});b.push_back({out[i],out[i+1],out[i+2]});}
    std::sort(a.begin(),a.end());std::sort(b.begin(),b.end());
    bool same=a==b&&std::all_of(out.begin(),out.end(),[](unsigned x){return x<8;});
    std::printf("{\"triangles\":6,\"vertex_count\":8,\"oriented_triangle_multiset_preserved\":%s,\"pass\":%s}\n",same?"true":"false",same?"true":"false");
    return same?0:2;
}
