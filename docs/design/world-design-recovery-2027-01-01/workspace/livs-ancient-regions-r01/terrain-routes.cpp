#include <iostream>
#include <fstream>
#include <vector>
#include <queue>
#include <cmath>
#include <limits>
#include <cstdint>
#include <algorithm>
#include <iomanip>
#include <string>
using namespace std;
int main(int argc,char**argv){
 if(argc!=6)return 2;const int H=1500,W=3000,N=H*W;const double R=1250,pi=acos(-1);
 vector<uint8_t>L(N);vector<int16_t>height(N);ifstream lf(argv[1],ios::binary),hf(argv[2],ios::binary);lf.read((char*)L.data(),N);hf.read((char*)height.data(),2*N);if(!lf||!hf)return 3;
 ifstream pairs(argv[3]);ofstream f(argv[4]),paths(argv[5]);f<<"id\tfrom\tto\tprofile\tconnected_common_land\tpath_found\tpath_cells\tdistance_km\tcost_km_proxy\tmax_coarse_grade\n";paths<<"id\tprofile\tsequence\tcell_id\n";f<<fixed<<setprecision(5);
 vector<double>lat(H),ew(H),ns(H),sinh(H),cosh(H),sinlon(W),coslon(W);for(int y=0;y<H;y++){lat[y]=asin(1-2*(y+.5)/H);sinh[y]=sin(lat[y]);cosh[y]=cos(lat[y]);ew[y]=2*R*asin(cosh[y]*sin(pi/W));}
 for(int y=0;y<H-1;y++)ns[y]=R*abs(lat[y+1]-lat[y]);for(int x=0;x<W;x++){double lo=(x+.5)*2*pi/W-pi;sinlon[x]=sin(lo);coslon[x]=cos(lo);}
 double inf=numeric_limits<double>::infinity();vector<double>dist(N,inf);vector<int>parent(N,-1),touched;
 string id,a,b;int start,goal,connected;
 using P=pair<double,int>;
 while(pairs>>id>>a>>b>>start>>goal>>connected){for(int profile=0;profile<3;profile++){
  string name=profile==0?"land_only":profile==1?"grade12":"grade06";double cap=profile==0?inf:profile==1?.12:.06;
  if(!connected){f<<id<<"\t"<<a<<"\t"<<b<<"\t"<<name<<"\t0\t0\t0\t\t\t\n";continue;}
  const int gy=goal/W,gx=goal%W;auto heur=[&](int u){int y=u/W,x=u%W;double dot=sinh[y]*sinh[gy]+cosh[y]*cosh[gy]*(sinlon[x]*sinlon[gx]+coslon[x]*coslon[gx]);return R*acos(max(-1.0,min(1.0,dot)));};
  priority_queue<P,vector<P>,greater<P>>q;dist[start]=0;parent[start]=-1;touched.clear();touched.push_back(start);q.push({heur(start),start});bool found=false;
  while(!q.empty()){
   auto [prio,u]=q.top();q.pop();if(prio>dist[u]+heur(u)+1e-8)continue;if(u==goal){found=true;break;}
   int y=u/W,x=u%W;int nb[4]={y*W+(x+1)%W,y*W+(x+W-1)%W,u+W,u-W};
   double len[4]={ew[y],ew[y],y<H-1?ns[y]:0,y>0?ns[y-1]:0};
   for(int k=0;k<4;k++){
    if((k==2&&y==H-1)||(k==3&&y==0))continue;int v=nb[k];if(!L[v])continue;double grade=abs((int)height[v]-(int)height[u])/(len[k]*1000.0);if(grade>cap)continue;double cost=len[k]*(profile==0?1:1+3*grade);double nd=dist[u]+cost;
    if(nd<dist[v]){if(!isfinite(dist[v]))touched.push_back(v);dist[v]=nd;parent[v]=u;q.push({nd+heur(v),v});}
   }
  }
  if(found){
   vector<int>path;for(int u=goal;u>=0;u=parent[u])path.push_back(u);reverse(path.begin(),path.end());double d=0,gmax=0;for(int k=1;k<(int)path.size();k++){int u=path[k-1],v=path[k],y=u/W,vy=v/W;double len=y==vy?ew[y]:ns[min(y,vy)];d+=len;gmax=max(gmax,abs((int)height[v]-(int)height[u])/(len*1000.0));}
   f<<id<<"\t"<<a<<"\t"<<b<<"\t"<<name<<"\t1\t1\t"<<path.size()<<"\t"<<d<<"\t"<<dist[goal]<<"\t"<<gmax<<"\n";
   for(int k=0;k<(int)path.size();k++)paths<<id<<"\t"<<name<<"\t"<<k<<"\t"<<path[k]<<"\n";
  }else f<<id<<"\t"<<a<<"\t"<<b<<"\t"<<name<<"\t1\t0\t0\t\t\t\n";
  for(int u:touched){dist[u]=inf;parent[u]=-1;}
 }}
}
