// LIVS R01, isolated C++17 design experiment. Metres, seconds, kilograms, Z-up.
// No authored positions after t=0, no mesh cache reader or game code.
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <ctime>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

using namespace std;
namespace fs = std::filesystem;
static void check(bool ok, const string& message) { if (!ok) throw runtime_error(message); }
struct V {
    double x=0, y=0, z=0;
    V operator+(V p) const { return {x+p.x,y+p.y,z+p.z}; }
    V operator-(V p) const { return {x-p.x,y-p.y,z-p.z}; }
    V operator*(double a) const { return {x*a,y*a,z*a}; }
    V operator/(double a) const { return *this * (1/a); }
    V& operator+=(V p) { return *this=*this+p; }
    V& operator-=(V p) { return *this=*this-p; }
    double dot(V p) const { return x*p.x+y*p.y+z*p.z; }
    double sq() const { return dot(*this); }
    double norm() const { return sqrt(sq()); }
    bool finite() const { return isfinite(x)&&isfinite(y)&&isfinite(z); }
};
static ostream& operator<<(ostream& out,V v){return out<<v.x<<' '<<v.y<<' '<<v.z;}
static istream& operator>>(istream& in,V& v){return in>>v.x>>v.y>>v.z;}
struct Input {double t=0; V support,air,offset;};
struct Target {
    vector<Input> keys;
    explicit Target(const fs::path& path){
        ifstream in(path);
        size_t n=0; in>>n;
        check(n>=2 && n<=512,"input key count");
        for(size_t i=0;i<n;i++){
            Input k;
            check(bool(in>>k.t>>k.support>>k.air>>k.offset)&&isfinite(k.t)&&k.support.finite()&&k.air.finite()&&k.offset.finite(),"input key");
            check(!i?k.t==0:k.t>keys.back().t,"key order");
            keys.push_back(k);
        }
        string tail;
        check(!(in>>tail)&&keys.back().t>=2.,"event duration or trailing data");
    }
    Input at(double t)const{
        for(size_t i=1;i<keys.size();i++){
            auto a=keys[i-1], b=keys[i];
            if(t<=b.t){
                double q=(t-a.t)/(b.t-a.t);q=q*q*(3-2*q);
                return {t,a.support+(b.support-a.support)*q,a.air+(b.air-a.air)*q,a.offset+(b.offset-a.offset)*q};
            }
        }
        return keys.back();
    }
};
struct Node { V p,v,old,rest; double inv=0,mass=0; int id=0; };
enum Family { Weft, Warp, Length, Shear };
struct Distance { int i,j; Family kind; double rest,alpha,lambda=0; };
struct Bend { int a,b,c; double alpha; V rest,lambda; };
struct Facet { int i,j,k; }; // segment if k<0
struct Bary { double u,v,w; };
static Bary segment(V a,V b,V origin){
    V d=b-a;
    double q=clamp((origin-a).dot(d)/max(d.sq(),1e-30),0.,1.);
    return {1-q,q,0};
}
static Bary closest(V a,V b,V c,V p){
    // Interior normal projection, otherwise find nearest point on the three boundaries.
    V e=b-a,f=c-a,r=p-a;
    double ee=e.sq(),ef=e.dot(f),ff=f.sq(),det=ee*ff-ef*ef;
    if(det>1e-26){
        double t=(r.dot(e)*ff-r.dot(f)*ef)/det, s=(r.dot(f)*ee-r.dot(e)*ef)/det;
        if(t>=0 && s>=0 && t+s<=1)return {1-t-s,t,s};
    }
    auto ab=segment(a,b,p),bc=segment(b,c,p),ca=segment(c,a,p);
    double x=(a*ab.u+b*ab.v-p).sq(),y=(b*bc.u+c*bc.v-p).sq(),z=(c*ca.u+a*ca.v-p).sq();
    if(x<=y && x<=z)return ab;
    if(y<=z)return {0,bc.u,bc.v};
    return {ca.v,0,ca.u};
}
struct Settings {
    int hz=240,it=12;
    double xk=0,yk=0,sk=0,flex=0,mu=0,drag=0;
    bool collisions=true;
    double dt() const {return 1./hz;}
    explicit Settings(const fs::path& path){
        ifstream s(path);
        check(bool(s>>hz>>it>>xk>>yk>>sk>>flex>>mu>>drag>>collisions),"invalid settings");
        string extra;
        check(!(s>>extra)&&hz>=60&&hz<=960&&hz%60==0&&it>=1&&it<=128&&xk>0&&yk>0&&sk>0&&flex>0&&mu>=0&&mu<=2&&drag>=0&&drag<60,"settings range");
    }
};
struct Model {
    vector<Node> nodes;
    vector<Distance> links;
    vector<Bend> bends;
    vector<Facet> surface;
    Settings s;
    int nx=0,ny=0;
    V center;
    double radius=0,margin=0;
    bool hair=false;
    string signature;
    int step=0,corrections=0;
    double frictionTravel=0;
    Model(const fs::path& path, const Settings& cfg):s(cfg) {
        ifstream file(path);string type,magic;
        double density;
        check(bool(file>>magic>>type>>signature>>nx>>ny>>center>>radius>>margin>>density),"incomplete shape");
        check(magic=="LIVS1" && (type=="cloth"||type=="hair")&&nx>=3&&ny>=1&&nx<=129&&ny<=129&&density>0&&radius>0&&margin>=0&&center.finite(),"invalid shape");
        hair=type=="hair";
        check(hair||ny>=3,"cloth rows");
        for(int i=0;i<nx*ny;i++){
            Node p; int pin=0;
            check(bool(file>>p.id>>pin>>p.rest)&&p.rest.finite()&&(pin==0||pin==1),"bad rest data");
            p.p=p.old=p.rest;
            p.inv=pin?0.:1.;
            nodes.push_back(p);
        }
        string extra;check(!(file>>extra),"trailing shape input");
        auto length=[&](int i,int j){return (nodes[i].rest-nodes[j].rest).norm();};
        auto dist=[&](int a,int b,Family kind,double stiffness){
            check(length(a,b)>1.e-7&&stiffness>0,"zero extent");
            links.push_back({a,b,kind,length(a,b),1./stiffness});
        };
        auto bend=[&](int a,int b,int c,double stiffness){
            V q=nodes[a].rest-nodes[b].rest*2+nodes[c].rest;
            // Fixed support axes. No twist or rotating material frame in this test.
            bends.push_back({a,b,c,1./stiffness,hair?q:V{},V{}});
        };
        double dx=length(0,1),dy=hair?1.:length(0,nx);
        for(int y=0;y<ny;y++)for(int x=0;x<nx;x++){
            int i=x+nx*y;
            if(!hair) {
                nodes[i].mass=density*dx*dy*((x==0||x==nx-1)?.5:1.)*((y==0||y==ny-1)?.5:1.);
                if(x+1<nx)dist(i,i+1,Weft,s.xk*dy/dx);
                if(y+1<ny)dist(i,i+nx,Warp,s.yk*dx/dy);
                if(x+2<nx)bend(i,i+1,i+2,s.flex*dy/(dx*dx*dx));
                if(y+2<ny)bend(i,i+nx,i+2*nx,s.flex*dx/(dy*dy*dy));
                if(x+1<nx&&y+1<ny){
                    dist(i,i+nx+1,Shear,s.sk);
                    dist(i+1,i+nx,Shear,s.sk);
                    surface.push_back({i,i+1,i+1+nx});
                    surface.push_back({i,i+nx+1,i+nx});
                }
            }else {
                if(x+1<nx){
                    double l=length(i,i+1);
                    dist(i,i+1,Length,s.xk/l);
                    surface.push_back({i,i+1,-1});
                    for(int v:{i,i+1})nodes[v].mass+=density*l*.5;
                }
                if(x+2<nx){
                    double ds=.5*(length(i,i+1)+length(i+1,i+2));
                    bend(i,i+1,i+2,s.flex/(ds*ds*ds));
                }
            }
        }
        for(auto &p:nodes){
            check(p.mass>0&&isfinite(p.mass),"mass");
            if(p.inv)p.inv=1/p.mass;
        }
    }
    void solve(Distance& e,double invdt2){
        Node& a=nodes[e.i]; Node& b=nodes[e.j];
        V d=b.p-a.p;
        double n=d.norm(), alpha=e.alpha*invdt2;
        if(n<1.e-14)return;
        // Macklin et al., 2016, eq. 18. One accumulated multiplier per substep.
        double dl=(-(n-e.rest)-alpha*e.lambda)/(a.inv+b.inv+alpha);
        e.lambda+=dl;
        V grad=d*(dl/n);
        a.p-=grad*a.inv; b.p+=grad*b.inv;
    }
    void solve(Bend& e,double invdt2){
        Node& a=nodes[e.a]; Node& b=nodes[e.b]; Node& c=nodes[e.c];
        V C=a.p-b.p*2+c.p-e.rest;
        double alpha=e.alpha*invdt2;
        V dl=(C+e.lambda*alpha)*(-1./(a.inv+4*b.inv+c.inv+alpha));
        e.lambda+=dl;
        a.p+=dl*a.inv; b.p-=dl*(2*b.inv); c.p+=dl*c.inv;
    }
    Bary bary(const Facet& f,V c)const{
        V a=nodes[f.i].p,b=nodes[f.j].p;
        return f.k<0?segment(a,b,c):closest(a,b,nodes[f.k].p,c);
    }
    V interpolate(const Facet& f,Bary b)const{
        return nodes[f.i].p*b.u+nodes[f.j].p*b.v+(f.k<0?V{}:nodes[f.k].p*b.w);
    }
    double gap(V c)const {
        double g=numeric_limits<double>::infinity();
        for(auto f:surface)g=min(g,(interpolate(f,bary(f,c))-c).sq());
        return sqrt(g)-radius;
    }
    void contact(V centerNow,V travel,bool friction){
        const double target=radius+margin;
        for(const auto& f:surface){
            auto &a=nodes[f.i],&b=nodes[f.j],&c=nodes[f.k<0?f.j:f.k];
            // Exact local closest point after AABB rejection.
            if(min({a.p.z,b.p.z,c.p.z})>centerNow.z+target||max({a.p.z,b.p.z,c.p.z})<centerNow.z-target||
               min({a.p.x,b.p.x,c.p.x})>centerNow.x+target||max({a.p.x,b.p.x,c.p.x})<centerNow.x-target||
               min({a.p.y,b.p.y,c.p.y})>centerNow.y+target||max({a.p.y,b.p.y,c.p.y})<centerNow.y-target) continue;
            auto q=bary(f,centerNow);
            V d=interpolate(f,q)-centerNow;
            if(d.sq()>=target*target)continue;
            double r=d.norm(), den=q.u*q.u*a.inv+q.v*q.v*b.inv+q.w*q.w*c.inv;
            check(den>0&&r>1e-13,"infeasible contact");
            V normal=d/r;
            double depth=target-r;
            V correction=normal*depth;
            if(friction && s.mu>0){
                V rel=(a.p-a.old)*q.u+(b.p-b.old)*q.v+(c.p-c.old)*q.w-travel;
                V tan=rel-normal*normal.dot(rel);
                double dist=tan.norm();
                if(dist>1.e-14){
                    double amount=min(dist,s.mu*depth);
                    correction-=tan*(amount/dist);
                    frictionTravel+=amount;
                }
            }
            correction=correction/den;
            a.p+=correction*(a.inv*q.u);
            b.p+=correction*(b.inv*q.v);
            if(f.k>=0)c.p+=correction*(c.inv*q.w);
            corrections++;
        }
    }
    void advance(const Input& before,const Input& now){
        const double h=s.dt(), invdt2=double(s.hz)*s.hz, drag=exp(-s.drag*h);
        corrections=0;frictionTravel=0;
        for(auto& p:nodes){
            p.old=p.p;
            if(!p.inv){p.p=p.rest+now.support;continue;}
            p.v=(p.v+V{0,0,-9.81}*h)*drag+now.air*(1-drag);
            p.p+=p.v*h;
        }
        for(auto& x:links)x.lambda=0;
        for(auto& x:bends)x.lambda={};
        V c=center+now.offset,dc=now.offset-before.offset;
        for(int i=0;i<s.it;i++){
            if(i%2==0){
                for(auto& x:bends)solve(x,invdt2);
                for(auto& x:links)solve(x,invdt2);
            }else{
                for(auto it=bends.rbegin();it!=bends.rend();++it)solve(*it,invdt2);
                for(auto it=links.rbegin();it!=links.rend();++it)solve(*it,invdt2);
            }
            if(s.collisions)contact(c,dc,true);
        }
        if(s.collisions)for(int i=0;i<3;i++)contact(c,dc,false);
        for(auto& p:nodes)p.v=(p.p-p.old)/h;
        ++step;
    }
    // The rest contract, IDs, parameters, phase, position and velocity define a restart.
    // XPBD multipliers intentionally reset at each time step.
    string header()const{
        ostringstream out;
        out<<setprecision(17)<<"LIVS_STATE_1 "<<signature<<' '<<nx<<' '<<ny<<' '<<s.hz<<' '<<s.it
           <<' '<<s.xk<<' '<<s.yk<<' '<<s.sk<<' '<<s.flex<<' '<<s.mu<<' '<<s.drag<<' '<<s.collisions;
        return out.str();
    }
    void save(const fs::path& path,const Input& k)const{
        ofstream out(path);
        out<<setprecision(17)<<header()<<'\n'<<step<<' '<<k.support<<' '<<k.air<<' '<<k.offset<<'\n';
        for(const auto& p:nodes)out<<p.id<<' '<<p.p<<' '<<p.v<<'\n';
        out.close();check(bool(out),"snapshot write");
    }
    void load(const fs::path& path,const Target& drive){
        ifstream in(path);
        string line;getline(in,line);
        check(line==header(),"state contract mismatch");
        V pose,air,offset;
        check(bool(in>>step>>pose>>air>>offset)&&step>=0&&step<=s.hz*2,"state step");
        Input k=drive.at(step*s.dt());
        check((k.support-pose).norm()<1e-12&&(k.air-air).norm()<1e-12&&(k.offset-offset).norm()<1e-12,"state input mismatch");
        for(auto& p:nodes){
            int id;
            check(bool(in>>id>>p.p>>p.v)&&p.id==id&&p.p.finite()&&p.v.finite(),"state node");
            check(p.inv||(p.p-p.rest-pose).norm()<1e-10,"state anchor");
            p.old=p.p;
        }
        string extra;check(!(in>>extra),"state trailing data");
    }
    void metrics(ostream& out,const Input& k,double cpu,double wall)const{
        double stretch=0,compress=0,shear=0,bend=0,pin=0,velocity=0,rmax=0,ke=0,geom=0,elastic=0;
        double xy[2]={0,0};
        V mean;
        for(const auto& p:nodes){
            check(p.p.finite()&&p.v.finite(),"nonfinite state");
            if(!p.inv)pin=max(pin,(p.p-p.rest-k.support).norm());
            velocity=max(velocity,p.v.norm()); ke+=.5*p.mass*p.v.sq();
            mean+=p.p;
        }
        for(const auto& d:links){
            double c=(nodes[d.i].p-nodes[d.j].p).norm()-d.rest;
            double rel=c/d.rest;
            if(d.kind==Shear)shear=max(shear,abs(rel));
            else {
                stretch=max(stretch,rel);compress=max(compress,-rel);
                if(d.kind==Weft||d.kind==Warp)xy[d.kind]=max(xy[d.kind],rel);
            }
            geom=max(geom,abs(c));
            rmax=max(rmax,abs(c+d.alpha*d.lambda*s.hz*s.hz));
            elastic+=.5*c*c/d.alpha;
        }
        for(const auto& e:bends){
            V c=nodes[e.a].p-nodes[e.b].p*2+nodes[e.c].p-e.rest;
            bend=max(bend,c.norm());
            rmax=max(rmax,(c+e.lambda*(e.alpha*s.hz*s.hz)).norm());
            elastic+=.5*c.sq()/e.alpha;
        }
        double gapM=gap(center+k.offset);
        check(isfinite(elastic)&&isfinite(ke)&&isfinite(gapM)&&isfinite(rmax),"nonfinite metrics");
        mean=mean/double(nodes.size());
        out<<step<<','<<k.t<<','<<stretch<<','<<compress<<','<<xy[0]<<','<<xy[1]<<','<<shear<<','<<bend<<','
           <<rmax<<','<<geom<<','<<pin<<','<<gapM<<','<<max(0.,margin-gapM)<<','<<max(0.,-gapM)<<','
           <<corrections<<','<<frictionTravel<<','<<velocity<<','<<ke<<','<<elastic<<','
           <<mean.x<<','<<mean.y<<','<<mean.z<<','<<k.support.x<<','<<k.support.y<<','<<k.support.z<<','
           <<k.air.x<<','<<k.air.y<<','<<k.air.z<<','<<k.offset.x<<','<<k.offset.y<<','<<k.offset.z<<','<<cpu<<','<<wall<<'\n';
    }
    void frame(ostream& out)const{
        for(auto &p:nodes){
            double d[]={p.p.x,p.p.y,p.p.z,p.v.x,p.v.y,p.v.z};
            out.write(reinterpret_cast<const char*>(d),sizeof(d));
        }
    }
};
int main(int argc,char**argv){
    try{
        check(argc==5||argc==6,"usage: lab SHAPE SETTINGS KEYS NEW_OUT [STATE]");
        Model m(argv[1],Settings(argv[2]));
        Target drive(argv[3]);
        Input start=drive.at(0);
        check(start.support.norm()<1.e-12,"initial support");
        check(m.gap(m.center+start.offset)>m.margin,"initial contact or intersection rejected");
        if(argc==6)m.load(argv[5],drive);
        fs::path out(argv[4]);
        check(fs::create_directory(out),"new output directory required");
        ofstream log(out/"trace.csv"),frame(out/"frames.f64",ios::binary);
        log<<setprecision(12)<<"step,t_s,stretch,compression,weft,warp,shear,bend_m,residual_m,edge_error_m,pin_m,gap_m,margin_deficit_m,intrusion_m,projections,friction_sum_m,vmax_m_s,kinetic_J,elastic_J,cx_m,cy_m,cz_m,px,py,pz,wx,wy,wz,ox,oy,oz,cpu_us,wall_us\n";
        Input k=drive.at(m.step*m.s.dt());
        int first=m.step;
        m.frame(frame);
        if(!first)m.metrics(log,k,0,0);
        while(m.step<2*m.s.hz){
            Input next=drive.at((m.step+1)*m.s.dt());
            auto t0=chrono::steady_clock::now();
            auto c0=clock();
            m.advance(k,next);
            auto c1=clock();
            auto t1=chrono::steady_clock::now();
            k=next;
            double us=(c1-c0)*1.e6/CLOCKS_PER_SEC;
            m.metrics(log,k,us,chrono::duration<double,micro>(t1-t0).count());
            if(m.step%(m.s.hz/60)==0)m.frame(frame);
            if(m.step==m.s.hz/2)m.save(out/"fork.txt",k);
            if(m.step==m.s.hz*5/4)m.save(out/"moving.txt",k);
        }
        m.save(out/"end.txt",k);
        log.close();frame.close();
        check(bool(log)&&bool(frame),"write failed");
        cout<<"R01 nodes="<<m.nodes.size()<<" links="<<m.links.size()<<" bends="<<m.bends.size()
            <<" step="<<first<<".."<<m.step<<" finite=1\n";
    }catch(const exception& e){cerr<<e.what()<<'\n';return 2;}
}
