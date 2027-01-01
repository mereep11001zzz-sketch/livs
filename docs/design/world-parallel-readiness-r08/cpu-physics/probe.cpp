// LIVS CPU rigid-body candidate, benign household objects. Jolt sample API conventions (CC0).
#include <Jolt/Jolt.h>
#include <Jolt/RegisterTypes.h>
#include <Jolt/Core/Factory.h>
#include <Jolt/Core/TempAllocator.h>
#include <Jolt/Core/JobSystemThreadPool.h>
#include <Jolt/Physics/PhysicsSystem.h>
#include <Jolt/Physics/StateRecorderImpl.h>
#include <Jolt/Physics/Collision/Shape/BoxShape.h>
#include <Jolt/Physics/Body/BodyCreationSettings.h>
#include <chrono>
#include <cstdarg>
#include <cstdio>
#include <iomanip>
#include <iostream>
#include <string>
#include <vector>
using namespace JPH;
struct PairFilter: ObjectLayerPairFilter {
 bool ShouldCollide(ObjectLayer a,ObjectLayer b) const override {return a||b;}
};
struct BroadLayers: BroadPhaseLayerInterface {
 uint GetNumBroadPhaseLayers() const override {return 2;}
 BroadPhaseLayer GetBroadPhaseLayer(ObjectLayer l) const override {return BroadPhaseLayer(uint8(l));}
#if defined(JPH_EXTERNAL_PROFILE) || defined(JPH_PROFILE_ENABLED)
 const char *GetBroadPhaseLayerName(BroadPhaseLayer l) const override {return uint8(l)?"moving":"static";}
#endif
};
struct BroadFilter: ObjectVsBroadPhaseLayerFilter {
 bool ShouldCollide(ObjectLayer a,BroadPhaseLayer b) const override {return a||uint8(b);}
};
struct Scene {
 TempAllocatorMalloc temp;
 JobSystemThreadPool jobs;
 BroadLayers layers; PairFilter pair; BroadFilter broad; PhysicsSystem world;
 std::vector<BodyID> ids;
 Scene(int threads):jobs(cMaxPhysicsJobs,cMaxPhysicsBarriers,threads){
  world.Init(8192,0,65536,65536,layers,broad,pair);
  world.SetGravity(Vec3(0,-9.81f,0));
 }
 BodyID add(Vec3 half,RVec3 pos,bool moving,float friction,Vec3 v=Vec3::sZero(),bool sleep=true){
  BodyCreationSettings s(new BoxShape(half),pos,Quat::sIdentity(),moving?EMotionType::Dynamic:EMotionType::Static,moving?1:0);
  s.mAllowSleeping=sleep; s.mFriction=friction; s.mRestitution=0; s.mLinearDamping=0; s.mAngularDamping=0;
  auto &bi=world.GetBodyInterface();
  auto id=bi.CreateAndAddBody(s,moving?EActivation::Activate:EActivation::DontActivate);
  if(moving){bi.SetLinearVelocity(id,v);ids.push_back(id);}return id;
 }
 void step(int n,float dt){for(int k=0;k<n;k++) {auto e=world.Update(dt,1,&temp,&jobs);if(e!=EPhysicsUpdateError::None){std::cerr<<"physics error "<<int(e)<<" step "<<k<<"\n";std::abort();}}}
 void row(const char *phase,int i){
  auto &bi=world.GetBodyInterface();auto id=ids.at(i);auto p=bi.GetPosition(id);auto v=bi.GetLinearVelocity(id);auto q=bi.GetRotation(id);
  std::cout<<phase<<","<<i<<","<<p.GetX()<<","<<p.GetY()<<","<<p.GetZ()<<","<<v.GetX()<<","<<v.GetY()<<","<<v.GetZ()<<","<<q.GetX()<<","<<q.GetY()<<","<<q.GetZ()<<","<<q.GetW()<<"\n";
 }
 void all(const char *phase){for(int i=0;i<(int)ids.size();i++)row(phase,i);}
};
void setup(Scene &s,const std::string &mode,int count){
 if(mode=="fall"){s.add(Vec3(.25f,.25f,.25f),RVec3(0,10,0),true,0);return;}
 s.add(Vec3(100,.5f,100),RVec3(0,-.5,0),false,.5f);
 if(mode=="slide"||mode=="slide-free"){s.add(Vec3(.25,.25,.25),RVec3(0,.25f,0),true,mode=="slide"? .5f:0.f,Vec3(2,0,0));return;}
 if(mode=="stack"){for(int i=0;i<count;i++){s.add(Vec3(.25,.25,.25),RVec3(0,.25+i*.5,0),true,.5f);}return;}
 for(int i=0;i<count;i++)s.add(Vec3(.20,.20,.20),RVec3((i%64)*.65-21,.25+(i%5)*.12,(i/64)*.65-21),true,.5f,Vec3::sZero(),false);
}
static void trace(const char* fmt,...){va_list a;va_start(a,fmt);vfprintf(stderr,fmt,a);fprintf(stderr,"\n");va_end(a);}
int main(int argc,char **argv){
 if(argc!=6)return 2;
 std::string mode=argv[1];int rate=std::stoi(argv[2]),threads=std::stoi(argv[3]),count=std::stoi(argv[4]),seconds=std::stoi(argv[5]);
 if(rate<=0||threads<0||count<=0||count>4096||seconds<=0)return 2;
 RegisterDefaultAllocator();Trace = trace;Factory::sInstance=new Factory;RegisterTypes();
 {
  Scene first(threads);setup(first,mode,count);first.world.OptimizeBroadPhase();float dt=1.f/rate;
  std::cout<<std::setprecision(10)<<"phase,id,x,y,z,vx,vy,vz,qx,qy,qz,qw\n";
  first.step(rate,dt); if(mode=="fall") {first.all("one_second");}
  else{
    StateRecorderImpl checkpoint;first.world.SaveState(checkpoint);std::cerr<<"checkpoint_bytes="<<checkpoint.GetDataSize()<<"\n";
    auto start=std::chrono::steady_clock::now();
    first.step(seconds*rate,dt);
    auto end=std::chrono::steady_clock::now();
    first.all("continuous");
    std::cerr<<"elapsed_seconds="<<std::chrono::duration<double>(end-start).count()<<" steps="<<seconds*rate<<" bodies="<<first.ids.size()<<"\n";
    checkpoint.Rewind();
    if(!first.world.RestoreState(checkpoint))return 3;
    first.step(seconds*rate,dt);first.all("restored");
    Scene reopened(threads);setup(reopened,mode,count);reopened.world.OptimizeBroadPhase();
    checkpoint.Rewind();if(!reopened.world.RestoreState(checkpoint))return 4;
    reopened.step(seconds*rate,dt);reopened.all("reopened");
  }
 }
 UnregisterTypes();delete Factory::sInstance;Factory::sInstance=nullptr;return 0;
}
