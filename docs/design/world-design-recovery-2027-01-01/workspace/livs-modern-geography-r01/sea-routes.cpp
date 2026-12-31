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
 vector<uint8_t>S(N);vector<int16_t>h(N);ifstream lf(argv[1],ios::binary),hf(argv[2],ios::binary);lf.read((char*)S.data(),N);hf.read((char*)h.data(),2*N);if(!lf||!hf)return 3;
 ifstream in(argv[3]);ofstream f(argv[4]),paths(argv[5]);f<<"id\tprofile\tminimum_depth_proxy_m\tentry_depth_a_m\tentry_depth_b_m\tstatus\tpath_cells\tdistance_km\tminimum_path_depth_m\n";paths<<"id\tprofile\tsequence\tcell_id\n";f<<fixed<<setprecision(5);
 vector<double>lat(H),ew(H),ns(H),dn(H),ds(H),sinh(H),cosh(H),sl(W),cl(W);
 for(int y=0;y<H;y++){lat[y]=asin(1-2*(y+.5)/H);sinh[y]=sin(lat[y]);cosh[y]=cos(lat[y]);ew[y]=2*R*asin(cosh[y]*sin(pi/W));}
 for(int y=0;y<H-1;y++){ns[y]=R*abs(lat[y+1]-lat[y]);double m=2*R*asin(sqrt(pow(sin((lat[y+1]-lat[y])/2),2)+cosh[y]*cosh[y+1]*pow(sin(pi/W),2)));ds[y]=m;dn[y+1]=m;}
 for(int x=0;x<W;x++){double lo=(x+.5)*2*pi/W-pi;sl[x]=sin(lo);cl[x]=cos(lo);}
 vector<double>dist(N,numeric_limits<double>::infinity());vector<int>parent(N,-1),touched;
 using P=pair<double,int>;string id;int start,goal;int minv[3]={0,30,100};string prof[3]={"open_ocean","depth30_proxy","depth100_proxy"};
 auto nb=[&](int i,int dy,int dx){int y=i/W+dy,x=(i%W+dx+W)%W;return y<0||y>=H?-1:y*W+x;};
 int dirs[8][2]={{0,-1},{0,1},{-1,0},{1,0},{-1,-1},{-1,1},{1,-1},{1,1}};
 while(in>>id>>start>>goal){for(int q0=0;q0<3;q0++){
  int cap=minv[q0];string name=prof[q0];auto valid=[&](int v){return v>=0&&S[v]&&(-int(h[v])>=cap);};
  if(!S[start]||!S[goal])return 4;
  auto pre=[&](){f<<id<<"\t"<<name<<"\t"<<cap<<"\t"<<-int(h[start])<<"\t"<<-int(h[goal])<<"\t";};
  if(!valid(start)||!valid(goal)){pre();f<<"endpoint_depth_proxy_fail\t0\t\t\n";continue;}
  if(start==goal){pre();f<<"same_water_cell_resolution_limit\t1\t\t"<<-int(h[start])<<"\n";paths<<id<<"\t"<<name<<"\t0\t"<<start<<"\n";continue;}
  int gy=goal/W,gx=goal%W;auto heur=[&](int u){int y=u/W,x=u%W;double dot=sinh[y]*sinh[gy]+cosh[y]*cosh[gy]*(sl[x]*sl[gx]+cl[x]*cl[gx]);return R*acos(max(-1.0,min(1.0,dot)));};
  priority_queue<P,vector<P>,greater<P>>q;dist[start]=0;parent[start]=-1;touched.clear();touched.push_back(start);q.push({heur(start),start});bool found=false;
  while(!q.empty()){
   auto [pri,u]=q.top();q.pop();if(pri>dist[u]+heur(u)+1e-8)continue;if(u==goal){found=true;break;}int y=u/W;
   for(auto &d:dirs){int dy=d[0],dx=d[1],v=nb(u,dy,dx);if(!valid(v))continue;if(dx&&dy&&(!valid(nb(u,dy,0))||!valid(nb(u,0,dx))))continue;double len=!dy?ew[y]:!dx?(dy<0?ns[y-1]:ns[y]):(dy<0?dn[y]:ds[y]);double nd=dist[u]+len;
    if(nd<dist[v]){if(!isfinite(dist[v]))touched.push_back(v);dist[v]=nd;parent[v]=u;q.push({nd+heur(v),v});}
   }
  }
  if(found){vector<int>path;for(int u=goal;u>=0;u=parent[u])path.push_back(u);reverse(path.begin(),path.end());int depth=20000;for(int u:path)depth=min(depth,-int(h[u]));pre();f<<"geometric_path_candidate\t"<<path.size()<<"\t"<<dist[goal]<<"\t"<<depth<<"\n";for(int k=0;k<(int)path.size();k++)paths<<id<<"\t"<<name<<"\t"<<k<<"\t"<<path[k]<<"\n";}
  else{pre();f<<"no_path_with_proxy\t0\t\t\n";}
  for(int u:touched){dist[u]=numeric_limits<double>::infinity();parent[u]=-1;}
 }}
}
