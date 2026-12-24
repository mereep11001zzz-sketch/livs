// HP04/DP01. One freely moving contact point, one translating round obstacle.
// The input/output use millimetres and milliseconds. 1 mm/ms = 1 m/s.
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <ctime>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;
namespace fs=std::filesystem;
constexpr double T=1000./60., R=50.;
enum class Gate {resident, instantaneous, interval, off};
const array<string,4> names{"resident","instant","envelope","off"};
struct Test {
    int amplitude,steps,updates;
    Gate gate;
    bool response=true, chord=false;
    string id()const {
        return string(chord?"chord_":"pulse_")+to_string(amplitude)+"_"+names.at(int(gate))
            +(response?"_solve_":"_observe_")+to_string(steps)+"_"+to_string(updates);
    }
};
struct Result {
    double first=-1,last=-1,pre=0,post=0,travel=0,draw=0,speed=0,x=0,v=0;
    int refresh=0,tests=0,hits=0,projections=0;
};
static double center(double u,double a){return 80.-a*16.*u*u*(1.-u)*(1.-u);}
static double dp(double u,double a){return a*32.*u*(1.-u)*(1.-2.*u);}

// Independently audit each uncorrected flight, including the open interval. The
// derivative of x(u)+R-d(u) is monotone on the three spans below. Bisection
// stays out of the live collision decision and out of the timed region.
static double worst(double a,double u0,double u1,double x0,double x1){
    const double slope=(x1-x0)/(u1-u0);
    auto gap=[&](double u){return x0+(u-u0)*slope+R-center(u,a);};
    double peak=max({0.,gap(u0),gap(u1)});
    const double r=(3.-sqrt(3.))/6.;
    double lo=max(r,u0),hi=min(1.-r,u1);
    // Only the middle span can contain an interior local maximum.
    if(lo<hi&&slope+dp(lo,a)>0&&slope+dp(hi,a)<0){
        for(int k=0;k<55;k++){
            double m=(lo+hi)*.5;
            if(slope+dp(m,a)>0)lo=m;else hi=m;
        }
        peak=max(peak,gap((lo+hi)*.5));
    }
    return peak;
}

template<bool audit> static Result run(Test s,double A,ostream* stream=nullptr){
    const double amp=s.chord?0.:A,h=T/s.steps;
    const int stride=s.updates?s.steps/s.updates:0;
    bool active=s.gate==Gate::resident;
    Result r;
    if(s.gate==Gate::instantaneous)++r.refresh; // At u=0 the 30 mm gap excludes this pair.
    for(int k=1;k<=s.steps;k++){
        double a=double(k-1)/s.steps,b=double(k)/s.steps;
        const double prev=r.x, prediction=prev+h*r.v;
        if(s.gate==Gate::instantaneous && k%stride==0){
            active=center(b,amp)-R<=prediction;
            ++r.refresh;
        }
        if(s.gate==Gate::interval && (k-1)%stride==0){
            // Broad-phase only. A bound for this particular curve and free flight.
            double end=double(k-1+stride)/s.steps;
            double minimum=center(clamp(.5,a,end),amp);
            active=minimum-R<=max(prev,prev+r.v*h*stride);
            ++r.refresh;
        }
        double x=prediction;
        bool hit=false;
        if(active){
            ++r.tests;
            double contact=center(b,amp)-R;
            if(x>=contact){
                hit=true;
                if(!r.hits)r.first=b*T;
                r.last=b*T;
                ++r.hits;
                if(s.response){
                    x=contact;
                    ++r.projections;
                }
            }
        }
        // One active normal of the sphere projection used by the main experiment.
        // No external force or tangent. Free velocity is the corrected difference.
        r.x=x;
        r.v=(x-prev)/h;
        r.speed=max(r.speed,abs(r.v));
        if constexpr(audit){
            double surface=center(b,A)-R;
            r.pre=max(r.pre,prediction-surface);
            r.post=max(r.post,x-surface);
            r.travel=max(r.travel,worst(A,a,b,prev,prediction));
            r.draw=max(r.draw,worst(A,a,b,prev,x));
            if(stream)*stream<<s.id()<<','<<k<<','<<b*T<<','<<surface<<','<<center(b,amp)-R<<','
                   <<active<<','<<hit<<','<<prediction<<','<<x<<','<<r.v<<','<<surface-prediction
                   <<','<<surface-x<<'\n';
        }
    }
    return r;
}
static void ensure(bool yes){if(!yes)throw runtime_error("contact experiment invariant");}
static volatile double keep;
static double bench(Test s,int n){
    volatile double amp=s.amplitude;
    double checksum=0;
    auto t=chrono::steady_clock::now();
    auto t0=clock();
    for(int k=0;k<n;k++){
        Result r=run<false>(s,amp);
        checksum+=r.first+r.last+r.hits+r.tests+r.refresh+r.projections+r.x+r.v+r.speed;
    }
    auto t1=clock();
    keep=checksum;
    double wall=chrono::duration<double,micro>(chrono::steady_clock::now()-t).count();
    ensure(isfinite(checksum)&&wall>0);
    return (t1-t0)*1.e6/CLOCKS_PER_SEC;
}
int main(int argc,char**argv){
    try{
        ensure(argc==2);
        fs::path dst=argv[1];
        ensure(fs::create_directory(dst));
        ofstream report(dst/"comparison.csv"),timing(dst/"batches.csv"),trace(dst/"trace.csv");
        report<<setprecision(14)<<"case,A_mm,path,gate,response,N,M,refresh_calls,narrow_tests,hits,projections,first_ms,last_ms,delay_ms,raw_peak_mm,sampled_pre_mm,sampled_post_mm,flight_peak_mm,linear_display_peak_mm,peak_speed_m_s,end_x_mm,cpu_p50_us,cpu_min_us,cpu_max_us,runs_per_batch\n";
        timing<<setprecision(12)<<"case,batch,repetitions,process_cpu_us,cpu_us_per_interval\n";
        trace<<setprecision(14)<<"case,step,t_ms,true_clearance_at_origin_mm,solver_clearance_at_origin_mm,candidate,hit,predicted_x_mm,corrected_x_mm,v_m_s,pre_gap_mm,post_gap_mm\n";
        const double enter=T*(1.-sqrt(1.-sqrt(30./45.)))/2.;
        cout<<setprecision(14)<<"T_ms="<<T<<" analytic start_ms="<<enter<<" exit_ms="<<T-enter<<'\n';
        vector<Test> suite;
        for(int amp:{45,25}){
            for(int n:{1,2,3,4,5,8,16,32,64,128,256,1024,4096,65536}){
                suite.push_back({amp,n,0,Gate::resident});
                suite.push_back({amp,n,1,Gate::interval});
            }
            for(int n:{1,4,16,64,256,65536}){
                for(int m:{1,2,4,8,16,32,64,128,256,65536}){
                    if(m>n||(n>256&&m!=1&&m!=64&&m!=n))continue;
                    suite.push_back({amp,n,m,Gate::instantaneous});
                }
            }
            for(int n:{1,64,65536}){
                suite.push_back({amp,n,0,Gate::resident,false});
                suite.push_back({amp,n,0,Gate::off,false});
                suite.push_back({amp,n,0,Gate::resident,true,true});
            }
        }
        for(auto s:suite){
            ensure(s.steps>0&&(!s.updates||s.steps%s.updates==0));
            bool save=(s.steps<=64|| (s.steps==65536 && s.gate==Gate::resident&&s.response&&!s.chord&&s.amplitude==45));
            auto r=run<true>(s,s.amplitude,save?&trace:nullptr);
            double ideal=max(0.,s.amplitude-30.);
            ensure(isfinite(r.travel+r.x+r.v+r.post)&&r.travel<=ideal+1.e-8);
            if(s.amplitude==25)ensure(!r.hits&&r.travel==0&&r.x==0);
            if(!s.response||s.chord||s.steps==1|| (s.gate==Gate::instantaneous&&s.updates==1)){
                ensure(r.x==0&&abs(r.travel-ideal)<1.e-8);
            }
            if(s.chord||s.gate==Gate::off)ensure(!r.hits);
            if(s.amplitude==45&&s.steps==65536&&s.gate==Gate::resident&&!s.chord){
                ensure(r.first>=enter&&r.first-enter<T/s.steps);
                if(s.response)ensure(r.travel<.003&&r.post<1.e-9);
            }
            auto plain=run<false>(s,s.amplitude);
            ensure(plain.x==r.x&&plain.v==r.v&&plain.hits==r.hits&&plain.first==r.first);
            int n=max(4,196608/s.steps);
            array<double,7> samples{};
            bench(s,max(n/8,1));
            for(int k=0;k<int(samples.size());k++){
                double t=bench(s,n);
                samples[k]=t/n;
                timing<<s.id()<<','<<k<<','<<n<<','<<t<<','<<t/n<<'\n';
            }
            sort(samples.begin(),samples.end());
            report<<s.id()<<','<<s.amplitude<<','<<(s.chord?"chord":"quartic")<<','<<names[int(s.gate)]
                <<','<<s.response<<','<<s.steps<<','<<s.updates<<','<<r.refresh<<','<<r.tests<<','<<r.hits<<','<<r.projections<<',';
            if(r.hits)report<<r.first<<','<<r.last<<','<<r.first-enter;
            else report<<",,";
            report<<','<<ideal<<','<<r.pre<<','<<r.post<<','<<r.travel<<','<<r.draw<<','<<r.speed<<','<<r.x
                  <<','<<samples[3]<<','<<samples[0]<<','<<samples[6]<<','<<n<<'\n';
        }
        report.close();timing.close();trace.close();
        ensure(report.good()&&timing.good()&&trace.good());
        cout<<"measured "<<suite.size()<<" settings, seven batches each. Audit excluded from CPU timing.\n";
    }catch(const exception& e){cerr<<e.what()<<'\n';return 2;}
}
