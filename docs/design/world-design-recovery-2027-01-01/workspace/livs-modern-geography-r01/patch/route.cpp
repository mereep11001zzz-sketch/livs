// Full-grid geographic spill-routing diagnostic. Same W52 D8 corner and priority order,
// exact periodic longitude, stable inland water IDs supplied by Python; no actual discharge.
#include <vector>
#include <queue>
#include <utility>
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <string>
#include <stdexcept>
using namespace std;
constexpr int H=1500,W=3000,N=H*W; constexpr double R=1250.,PI=3.14159265358979323846;
template<class T> vector<T> read(const string& p){vector<T> a(N);FILE*f=fopen(p.c_str(),"rb");if(!f||fread(a.data(),sizeof(T),N,f)!=N)throw runtime_error(p);fclose(f);return a;}
template<class T> void write(const string& p,const vector<T>& a){FILE*f=fopen(p.c_str(),"wb");if(!f||fwrite(a.data(),sizeof(T),a.size(),f)!=a.size())throw runtime_error(p);fclose(f);}
int main(int argc,char**argv){
 if(argc!=3)return 2; string s=argv[1],o=argv[2];auto z=read<int16_t>(s+"-z.bin");auto l=read<uint8_t>(s+"-land.bin");auto sea=read<uint8_t>(s+"-sea.bin");auto lake=read<int32_t>(s+"-lake.bin");
 vector<int32_t> spill(N,-1),rank(N,-1),next(N,-1),out(N,0),acc(N,0),order;vector<uint8_t> seed(N,0);
 auto nb=[&](int i,int dy,int dx){int y=i/W+dy,x=(i%W+dx+W)%W;return y<0||y>=H?-1:y*W+x;};
 auto corner=[&](int i,int dy,int dx){return !dy||!dx||(nb(i,dy,0)>=0&&l[nb(i,dy,0)]&&l[nb(i,0,dx)]);};
 int dirs[8][2]={{0,-1},{0,1},{-1,0},{1,0},{-1,-1},{-1,1},{1,-1},{1,1}};
 using P=pair<int,int>;priority_queue<P,vector<P>,greater<P>> heap;
 int count=0;for(int i=0;i<N;i++)if(l[i]){count++;int lk=0;bool ss=false;for(int d=0;d<4;d++){int j=nb(i,dirs[d][0],dirs[d][1]);if(j<0)continue;ss|=sea[j];if(lake[j]&&(!lk||lake[j]<lk))lk=lake[j];}
  if(ss||lk){seed[i]=1;out[i]=ss?i+1:lk;spill[i]=z[i];heap.push({spill[i],i});}acc[i]=1;}
 while(!heap.empty()){auto [h,i]=heap.top();heap.pop();rank[i]=order.size();order.push_back(i);
  for(auto&d:dirs){int j=nb(i,d[0],d[1]);if(j<0||!l[j]||spill[j]>=0||!corner(i,d[0],d[1]))continue;spill[j]=max(h,int(z[j]));next[j]=i;heap.push({spill[j],j});}}
 if((int)order.size()!=count)throw runtime_error("unreachable land");
 // Explicit spherical center-to-center metric, cardinal before diagonal: ties retain earlier candidate.
 vector<double> lat(H),ew(H),ns(H),diagN(H),diagS(H);
 for(int y=0;y<H;y++)lat[y]=asin(1.-2.*(y+.5)/H);
 for(int y=0;y<H;y++){ew[y]=2*R*asin(cos(lat[y])*sin(PI/W));if(y<H-1)ns[y]=R*(lat[y]-lat[y+1]);
 auto diag=[&](int q){double a=lat[y],b=lat[q];return 2*R*asin(sqrt(pow(sin((a-b)/2),2)+cos(a)*cos(b)*pow(sin(PI/W),2)));};
 if(y)diagN[y]=diag(y-1);if(y<H-1)diagS[y]=diag(y+1);}
 for(int i:order){if(seed[i])continue;double best=0;for(auto&d:dirs){int dy=d[0],dx=d[1],j=nb(i,dy,dx);if(j<0||!l[j]||rank[j]>=rank[i]||spill[j]>=spill[i]||!corner(i,dy,dx))continue;
 int y=i/W;double m=!dy?ew[y]:!dx?(dy<0?ns[y-1]:ns[y]):(dy<0?diagN[y]:diagS[y]);double v=(spill[i]-spill[j])/m;if(v>best){best=v;next[i]=j;}}
  int j=next[i];if(j<0||rank[j]>=rank[i]||spill[j]>spill[i])throw runtime_error("route rank");out[i]=out[j];}
 long long sum=0;for(auto it=order.rbegin();it!=order.rend();++it){int i=*it,j=next[i];if(j>=0)acc[j]+=acc[i];else sum+=acc[i];}
 if(sum!=count)throw runtime_error("conservation");
 write(o+"-next.bin",next);write(o+"-out.bin",out);write(o+"-acc.bin",acc);write(o+"-spill.bin",spill);write(o+"-rank.bin",rank);
 fprintf(stderr,"routed %d cells, terminal sum %lld\n",count,sum);
}
