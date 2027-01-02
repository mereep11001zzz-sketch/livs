#include "physics_bridge.h"
#include <cstdio>
#include <vector>
#include <limits>
#include <cstdlib>
int main(){
 int n=0;auto ck=[&](bool b){if(!b){std::fprintf(stderr,"failed check %d\n",n+1);std::exit(1);};++n;};
 auto make=[](double bx,double bz,int m=0){return livs_r18_phys_create_case(m,-1000,1100,500,1100,bx,bz);};
 ck(!make(999,1100));ck(!make(-1000,1100));ck(!make(11200,1100));ck(!make(1050,2499));ck(!make(1050,1100,1));ck(!make(std::numeric_limits<double>::quiet_NaN(),1100));
 auto a=make(1050,1100),b=make(1051,1100),c=make(1050,1100,2);ck(a&&b&&c);
 auto save=[](void*p){std::vector<char> x(livs_r18_phys_save(p,nullptr,0));livs_r18_phys_save(p,x.data(),x.size());return x;};
 auto x=save(a),y=save(b),z=save(c);ck(livs_r18_phys_load(b,x.data(),x.size())!=0&&save(b)==y);ck(livs_r18_phys_load(c,x.data(),x.size())!=0&&save(c)==z);
 double out[7];ck(livs_r18_phys_pose(a,3,out)!=0);ck(livs_r18_phys_velocity(a,-1,out)!=0);
 ck(livs_r18_phys_step(a,1201,0)!=0&&save(a)==x);
 auto x2=x;x2[0]='X';ck(livs_r18_phys_load(a,x2.data(),x2.size())!=0&&save(a)==x);
 ck(!livs_r18_phys_load(a,x.data(),x.size())&&save(a)==x);
 for(auto p:{a,b,c})livs_r18_phys_destroy(p);std::printf("%d independent geometry/ABI negative+positive checks passed\n",n);
}
