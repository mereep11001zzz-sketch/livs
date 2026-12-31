#include <iostream>
#include <fstream>
#include <vector>
#include <algorithm>
#include <cstdint>
#include <cmath>
using namespace std;
int main(int argc,char**argv){
 if(argc!=4)return 1;
 ifstream f(argv[1],ios::binary);int32_t n;f.read((char*)&n,4);
 vector<uint8_t> land(n);vector<int32_t> next(n),out(n),indeg(n,0),ord;
 f.read((char*)land.data(),n);f.read((char*)next.data(),4ll*n);f.read((char*)out.data(),4ll*n);
 int64_t ln=0,bad=0,terminals=0;
 for(int i=0;i<n;i++)if(land[i]){ln++;if(next[i]>=0){if(next[i]>=n||!land[next[i]]||out[i]!=out[next[i]])bad++;else indeg[next[i]]++;}else terminals++;}
 if(bad){cerr<<"bad downstream "<<bad<<endl;return 2;}
 for(int i=0;i<n;i++)if(land[i]&&!indeg[i])ord.push_back(i);
 for(size_t k=0;k<ord.size();k++){int v=next[ord[k]];if(v>=0&&!--indeg[v])ord.push_back(v);}
 if((int64_t)ord.size()!=ln){cerr<<"cycle "<<ln-ord.size()<<endl;return 3;}
 ifstream g(argv[2],ios::binary);ofstream h(argv[3],ios::binary);
 vector<double> flow(n);
 for(int m=0;m<12;m++){
   g.read((char*)flow.data(),8ll*n);if(!g)return 4;
   long double in=0,ex=0;
   for(int i:ord)in+=flow[i];
   for(int i:ord)if(next[i]>=0)flow[next[i]]+=flow[i];else ex+=flow[i];
   cout<<m+1<<" "<<(double)in<<" "<<(double)ex<<" "<<(double)(in-ex)<<endl;
   h.write((char*)flow.data(),8ll*n);
 }
 cerr<<"land "<<ln<<" terminals "<<terminals<<" cycles 0"<<endl;
}
