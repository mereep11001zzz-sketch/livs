#include <iostream>
#include <fstream>
#include <vector>
#include <queue>
#include <cmath>
#include <limits>
#include <cstdint>
#include <algorithm>
#include <string>
using namespace std;
int main(int argc,char**argv){
 if(argc!=5)return 2; int H=1500,W=3000,N=H*W; vector<uint8_t>L(N);ifstream li(argv[1],ios::binary);li.read((char*)L.data(),N);if(!li)return 3;
 ifstream seeds(argv[2]);ofstream dest(argv[3],ios::binary);double cap=stod(argv[4]);
 vector<double>east(H),south(H);const double R=1250,pi=acos(-1),dlon=2*pi/W;
 vector<double>lat(H);
 for(int r=0;r<H;r++)lat[r]=asin(1.0-2.0*(r+0.5)/H);
 for(int r=0;r<H;r++){double s=cos(lat[r])*sin(dlon/2);east[r]=2*R*asin(min(1.0,abs(s)));if(r+1<H)south[r]=R*abs(lat[r+1]-lat[r]);}
 vector<float>dist(N,numeric_limits<float>::infinity());vector<int>seen;
 int id,start;using Pair=pair<float,int>;uint64_t total=0;int seedn=0;
 while(seeds>>id>>start){
  if(start<0||start>=N||!L[start])return 4;
  priority_queue<Pair,vector<Pair>,greater<Pair>>q;seen.clear();dist[start]=0;q.push({0,start});seen.push_back(start);
  vector<pair<int,float>>v;
  while(!q.empty()){
    auto [dd,u]=q.top();q.pop();if(dd!=dist[u])continue;if(dd>cap)break;
    v.push_back({u,dd});int r=u/W,c=u%W;
    int xx[4]={r*W+(c+1)%W,r*W+(c+W-1)%W,u+W,u-W};
    double co[4]={east[r],east[r],r+1<H?south[r]:0,r>0?south[r-1]:0};
    for(int k=0;k<4;k++){
       if(k==2&&r==H-1||k==3&&r==0)continue;int w=xx[k];if(!L[w])continue;float nd=dd+co[k];
       if(nd<=cap&&nd<dist[w]){
          if(!isfinite(dist[w]))seen.push_back(w);dist[w]=nd;q.push({nd,w});
       }
    }
  }
  sort(v.begin(),v.end());
  uint32_t i=id,n=v.size();dest.write((char*)&i,4);dest.write((char*)&n,4);
  for(auto [u,dd]:v){uint32_t k=u;dest.write((char*)&k,4);dest.write((char*)&dd,4);}
  total+=n;seedn++;for(int u:seen)dist[u]=numeric_limits<float>::infinity();
 }
 cerr<<"seeds="<<seedn<<" reachable_records="<<total<<" cap_km="<<cap<<"\n";
}
