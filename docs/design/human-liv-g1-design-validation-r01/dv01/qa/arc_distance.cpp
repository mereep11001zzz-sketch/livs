// Euclidean distance from each point to the nearest segment on any closed loop.
// Branch-and-bound with exact clamped projections. No relation between vertex IDs required.
#include <algorithm>
#include <cmath>
#include <limits>
#include <numeric>
#include <vector>

namespace {
struct Point {
    double x,y;
    Point operator+(Point q) const {return {x+q.x,y+q.y};}
    Point operator-(Point q) const {return {x-q.x,y-q.y};}
    Point operator*(double a) const {return {x*a,y*a};}
    double dot(Point q) const {return x*q.x+y*q.y;}
    double sq() const {return dot(*this);}
    double axis(int k) const {return k==0 ? x:y;}
};
struct Segment {Point p,q;};
struct Result {double d2,x,y,id;};
static_assert(sizeof(Segment)==4*sizeof(double)&&sizeof(Result)==4*sizeof(double));
struct Box {
    Point lo,hi;
    int left,right,start,end;
    void include(Point p){
        lo.x=std::min(lo.x,p.x); lo.y=std::min(lo.y,p.y);
        hi.x=std::max(hi.x,p.x); hi.y=std::max(hi.y,p.y);
    }
    double lower(Point p) const{
        Point d{std::max({0.,lo.x-p.x,p.x-hi.x}),std::max({0.,lo.y-p.y,p.y-hi.y})};
        return d.sq();
    }
};
struct Index {
    const Segment* lines;
    std::vector<Box> nodes;
    std::vector<int> ids;
    Index(int n,const Segment* s):lines(s),ids(n) {
        std::iota(ids.begin(),ids.end(),0);
        nodes.reserve(2*n);
        build(0,n);
    }
    int build(int a,int b){
        const int i=static_cast<int>(nodes.size());
        const auto p=lines[ids[a]].p;
        nodes.push_back({p,p,-1,-1,a,b});
        Box &box=nodes[i];
        for(int j=a;j<b;++j) {
            box.include(lines[ids[j]].p);
            box.include(lines[ids[j]].q);
        }
        if(b-a>8){
            Point d=box.hi-box.lo;
            const int k=d.y>d.x;
            int m=(a+b)/2;
            auto center=[&](int r){return (lines[r].p+lines[r].q).axis(k);};
            std::nth_element(ids.begin()+a,ids.begin()+m,ids.begin()+b,
                [&](int r,int s){return center(r)<center(s);});
            box.left=build(a,m);
            box.right=build(m,b);
        }
        return i;
    }
    void visit(int i,Point p,Result& best) const{
        const Box& box=nodes[i];
        if(box.left<0){
            for(int r=box.start;r<box.end;++r){
                const int j=ids[r];
                const auto line=lines[j];
                const auto v=line.q-line.p;
                const auto t=v.sq()>0 ? std::clamp(v.dot(p-line.p)/v.sq(),0.,1.):0.;
                Point foot=line.p+v*t;
                double d2=(p-foot).sq();
                if(d2<best.d2||(d2==best.d2&&j<best.id))
                    best={d2,foot.x,foot.y,static_cast<double>(j)};
            }
        } else {
            int a=box.left,b=box.right;
            double da=nodes[a].lower(p),db=nodes[b].lower(p);
            if(da>db) {std::swap(da,db);std::swap(a,b);}
            if(da<=best.d2)visit(a,p,best);
            if(db<=best.d2)visit(b,p,best);
        }
    }
};
}
extern "C" int nearest(int n,const Segment* lines,int m,const Point* queries,Result* out){
    if(n<1||m<1||!lines||!queries||!out)return -1;
    Index index(n,lines);
    for(int i=0;i<m;++i){
        Result hit{std::numeric_limits<double>::infinity(),0.,0.,-1.};
        index.visit(0,queries[i],hit);
        if(hit.id<0)return -2;
        out[i]=hit;
    }
    return 0;
}
