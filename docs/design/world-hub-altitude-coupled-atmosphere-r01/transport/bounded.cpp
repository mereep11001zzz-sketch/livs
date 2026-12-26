#include <iostream>
#include <fstream>
#include <vector>
#include <queue>
#include <cmath>
#include <limits>
#include <algorithm>
#include <cstdint>
using namespace std;
template<class T> vector<T> file(const string& p,int n){vector<T> v(n);ifstream f(p,ios::binary);f.read((char*)v.data(),n*sizeof(T));if(!f)throw runtime_error("read "+p);return v;}
int main(int argc,char**argv){
 string pre=argv[1],out=argv[2];int H=stoi(argv[3]),W=stoi(argv[4]),r0=stoi(argv[5]),s=stoi(argv[6]),t=stoi(argv[7]),bound=stoi(argv[8]);double limit=stod(argv[9]);int n=H*W,step=50,B=bound/step,N=2*B+1;
 if(bound%step)throw runtime_error("offset step not exact");
 auto z=file<int16_t>(pre+"-z.bin",n);auto m=file<uint8_t>(pre+"-mask.bin",n);auto wet=file<uint8_t>(pre+"-wet.bin",n);
 vector<double> lat(H),dy(H),dx(H);
 for(int i=0;i<H;i++){lat[i]=asin(1.-2.*(r0+i+.5)/1500.);dx[i]=2500.*asin(cos(lat[i])*sin(M_PI/3000.));}
 for(int i=0;i<H-1;i++)dy[i]=1250.*abs(lat[i+1]-lat[i]);
 const float inf=numeric_limits<float>::infinity(); vector<float>d(n*N,inf);vector<int>pr(n*N,-1);
 using P=pair<float,int>;priority_queue<P,vector<P>,greater<P>>q;
 int ss=s*N+B,tt=t*N+B;d[ss]=0;q.emplace(0,ss);long long pop=0;
 while(!q.empty()){
  auto [cost,k]=q.top();q.pop();if(cost!=d[k])continue;pop++;if(k==tt)break;
  int cell=k/N,i=k%N,row=cell/W,col=cell%W;double deck=z[cell]+(i-B)*step;
  int neigh[4]={row>0?cell-W:-1,row+1<H?cell+W:-1,col>0?cell-1:-1,col+1<W?cell+1:-1};
  double dist[4]={row>0?dy[row-1]:0,row+1<H?dy[row]:0,dx[row],dx[row]};
  for(int v=0;v<4;v++){
   int x=neigh[v];if(x<0||!m[x])continue;double cap=limit*10*dist[v];
   int lo=max(0,(int)ceil((deck-cap-z[x])/step+B-1e-10)),hi=min(N-1,(int)floor((deck+cap-z[x])/step+B+1e-10));
   for(int j=lo;j<=hi;j++){
    if((x==s||x==t)&&j!=B)continue;
    int nxt=x*N+j;double off1=abs(i-B)*step,off2=abs(j-B)*step;
    double w=dist[v]*(1.+(off1+off2)/(2.*max(1,bound))+.75*((wet[cell]&1)||(wet[x]&1))+.35*((wet[cell]&2)||(wet[x]&2)));
    float nd=(float)(cost+w);if(nd<d[nxt]){d[nxt]=nd;pr[nxt]=k;q.emplace(nd,nxt);}
   }
  }
 }
 if(!isfinite(d[tt])){cout<<"NO "<<pop<<"\n";return 0;}
 vector<int32_t> path,offset;for(int k=tt;k>=0;k=pr[k]){path.push_back(k/N);offset.push_back((k%N-B)*step);if(k==ss)break;}reverse(path.begin(),path.end());reverse(offset.begin(),offset.end());
 ofstream f(out,ios::binary);int32_t count=path.size();f.write((char*)&count,4);f.write((char*)path.data(),count*4);f.write((char*)offset.data(),count*4);cout<<"YES "<<pop<<" "<<d[tt]<<"\n";
}
