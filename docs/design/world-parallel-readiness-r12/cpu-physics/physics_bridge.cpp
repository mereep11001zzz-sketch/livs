// LIVS R09 diagnostic household physical object. Jolt sample API conventions (CC0).
#include "physics_bridge.h"
#include <mutex>
#include <cmath>
#include <cstring>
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
  world.Init(32,0,128,128,layers,broad,pair);
  world.SetGravity(Vec3(0,-9.81f,0));
 }
 BodyID add(Vec3 half,RVec3 pos,bool moving,float friction,Vec3 v=Vec3::sZero(),bool sleep=true){
  BodyCreationSettings s(new BoxShape(half),pos,Quat::sIdentity(),moving?EMotionType::Dynamic:EMotionType::Static,moving?1:0);
  s.mAllowSleeping=sleep; s.mFriction=friction; if(moving){s.mOverrideMassProperties=EOverrideMassProperties::CalculateInertia;s.mMassPropertiesOverride.mMass=12.0f;} s.mRestitution=0; s.mLinearDamping=0; s.mAngularDamping=0;
  auto &bi=world.GetBodyInterface();
  auto id=bi.CreateAndAddBody(s,moving?EActivation::Activate:EActivation::DontActivate);
  if(moving){bi.SetLinearVelocity(id,v);ids.push_back(id);}return id;
 }
 int step(int n,float dt){for(int k=0;k<n;k++) {auto e=world.Update(dt,1,&temp,&jobs);if(e!=EPhysicsUpdateError::None)return 1;}return 0;}
};

static std::once_flag startup;
static void trace(const char* fmt,...){va_list a;va_start(a,fmt);vfprintf(stderr,fmt,a);fprintf(stderr,"\n");va_end(a);}
static void start(){RegisterDefaultAllocator();Trace=trace;Factory::sInstance=new Factory;RegisterTypes();}
extern "C" void* livs_jolt_create(){
 std::call_once(startup,start);auto* s=new Scene(0);
 // Floor spans native FX01 and intersection of both actual R07 furniture-room floors.
 s->add(Vec3(3.25f,.5f,2.25f),RVec3(1.75,-.5,.25),false,.5f);
 s->add(Vec3(3.10f,.5f,1.425f),RVec3(8.10,-.5,1.425),false,.5f);
 s->add(Vec3(.25f,.4f,.25f),RVec3(6.0,.4,1.0),true,.5f,Vec3(.4f,0,0),true);
 s->world.OptimizeBroadPhase();return s;
}
extern "C" void livs_jolt_destroy(void* p){delete static_cast<Scene*>(p);}
extern "C" int livs_jolt_step(void* p){return p?static_cast<Scene*>(p)->step(2,1.f/120):1;}
extern "C" int livs_jolt_pose(void* p,double out[7]){
 if(!p||!out)return 1;auto &s=*static_cast<Scene*>(p);auto id=s.ids[0];auto &bi=s.world.GetBodyInterface();
 auto pos=bi.GetPosition(id);auto q=bi.GetRotation(id);
 out[0]=1000.0*pos.GetX();out[1]=1000.0*pos.GetY();out[2]=1000.0*pos.GetZ();out[3]=q.GetX();out[4]=q.GetY();out[5]=q.GetZ();out[6]=q.GetW();
 for(int i=0;i<7;i++)if(!std::isfinite(out[i]))return 2;return 0;
}
extern "C" int livs_jolt_velocity(void* p,double out[6]){
 if(!p||!out)return 1;auto &s=*static_cast<Scene*>(p);auto &bi=s.world.GetBodyInterface();auto id=s.ids[0];
 auto v=bi.GetLinearVelocity(id);auto a=bi.GetAngularVelocity(id);
 out[0]=1000.0*v.GetX();out[1]=1000.0*v.GetY();out[2]=1000.0*v.GetZ();out[3]=a.GetX();out[4]=a.GetY();out[5]=a.GetZ();
 for(int i=0;i<6;i++)if(!std::isfinite(out[i]))return 2;return 0;
}
extern "C" size_t livs_jolt_save(void* p,char* dst,size_t capacity){
 if(!p)return 0;auto &s=*static_cast<Scene*>(p);StateRecorderImpl st;s.world.SaveState(st);auto data=st.GetData();
 if(dst&&capacity>=data.size())std::memcpy(dst,data.data(),data.size());return data.size();
}
extern "C" int livs_jolt_load(void* p,const char* src,size_t size){
 // This is a trusted diagnostic checkpoint; callers must use exact SHA, length, version, topology.
 if(!p||!src||!size||size>1024*1024)return 1;
 auto &s=*static_cast<Scene*>(p);StateRecorderImpl st;st.WriteBytes(src,size);st.Rewind();
 return (!s.world.RestoreState(st)||st.IsFailed())?2:0;
}

// R10: same authority/clock boundary as R09; actual reciprocal Jolt solver contact of two 12 kg boxes.
// Original R09 source above unchanged.
#include <Jolt/Physics/Collision/ContactListener.h>
struct R10Listener final : ContactListener {
 BodyID a,b; unsigned added=0,persisted=0;
 bool pair(const Body &x,const Body &y)const{
  auto i=x.GetID(),j=y.GetID();return (i==a&&j==b)||(i==b&&j==a);
 }
 void OnContactAdded(const Body& x,const Body& y,const ContactManifold&,ContactSettings&) override {if(pair(x,y))++added;}
 void OnContactPersisted(const Body& x,const Body& y,const ContactManifold&,ContactSettings&) override {if(pair(x,y))++persisted;}
};
struct R10World {
 R10Listener contact;
 Scene s{0};
 explicit R10World(int mode) {
  float friction=mode<2?.5f:0.f;
  s.add(Vec3(3.25f,.5f,2.25f),RVec3(1.75,-.5,.25),false,friction);
  s.add(Vec3(3.10f,.5f,1.425f),RVec3(8.10,-.5,1.425),false,friction);
  s.add(Vec3(.25f,.4f,.25f),RVec3(6.0,.4,1.0),true,friction,Vec3(.8f,0,0),mode<2);
  s.add(Vec3(.25f,.4f,.25f),RVec3(mode==1?6.8:6.55,.4,1.0),true,friction,Vec3::sZero(),mode<2);
  contact.a=s.ids[0];contact.b=s.ids[1];s.world.SetContactListener(&contact);
  if(mode==2){auto &bi=s.world.GetBodyInterface();bi.SetRestitution(s.ids[0],1);bi.SetRestitution(s.ids[1],1);}
  s.world.OptimizeBroadPhase();
 }
 ~R10World(){s.world.SetContactListener(nullptr);}
};
extern "C" void* livs_r10_phys_create_case(int mode){if(mode<0||mode>3)return nullptr;std::call_once(startup,start);return new R10World(mode);}
extern "C" void* livs_r10_phys_create(){return livs_r10_phys_create_case(0);}
extern "C" void livs_r10_phys_destroy(void* p){delete static_cast<R10World*>(p);}
extern "C" int livs_r10_phys_step(void* p){return p?static_cast<R10World*>(p)->s.step(2,1.f/120):1;}
extern "C" int livs_r10_phys_pose(void* p,int body,double out[7]){
 if(!p||!out||body<0||body>1)return 1;
 auto& s=static_cast<R10World*>(p)->s;auto id=s.ids[body];auto &bi=s.world.GetBodyInterface();auto pos=bi.GetPosition(id);auto q=bi.GetRotation(id);
 out[0]=1000.0*pos.GetX();out[1]=1000.0*pos.GetY();out[2]=1000.0*pos.GetZ();out[3]=q.GetX();out[4]=q.GetY();out[5]=q.GetZ();out[6]=q.GetW();
 for(int i=0;i<7;i++)if(!std::isfinite(out[i]))return 2;return 0;
}
extern "C" int livs_r10_phys_velocity(void* p,int body,double out[6]){
 if(!p||!out||body<0||body>1)return 1;
 auto& s=static_cast<R10World*>(p)->s;auto id=s.ids[body];auto &bi=s.world.GetBodyInterface();auto v=bi.GetLinearVelocity(id);auto a=bi.GetAngularVelocity(id);
 out[0]=1000.0*v.GetX();out[1]=1000.0*v.GetY();out[2]=1000.0*v.GetZ();out[3]=a.GetX();out[4]=a.GetY();out[5]=a.GetZ();
 for(int i=0;i<6;i++)if(!std::isfinite(out[i]))return 2;return 0;
}
extern "C" size_t livs_r10_phys_save(void* p,char* dst,size_t capacity){return p?livs_jolt_save(&static_cast<R10World*>(p)->s,dst,capacity):0;}
extern "C" int livs_r10_phys_load(void* p,const char* src,size_t size){return p?livs_jolt_load(&static_cast<R10World*>(p)->s,src,size):1;}
extern "C" int livs_r10_phys_contacts(void* p,unsigned out[2]){
 if(!p||!out)return 1;auto &contact=static_cast<R10World*>(p)->contact;out[0]=contact.added;out[1]=contact.persisted;return 0;
}

// R11: separate two-body upright proxy arena. All R09 and R10 source above remains unchanged.
// This is a constrained body proxy, not an anatomically complete human or a player controller.
#include <Jolt/Physics/Collision/Shape/CapsuleShape.h>
struct R11World {
 R10Listener contact; Scene s{0};
 explicit R11World(int mode){
  float friction=mode<2?.5f:0.f;
  s.add(Vec3(3.25f,.5f,2.25f),RVec3(1.75,-.5,.25),false,friction);
  s.add(Vec3(3.10f,.5f,1.425f),RVec3(8.10,-.5,1.425),false,friction);
  // The proxy is upright and translating only (explicit externally constrained rotational DOFs).
  BodyCreationSettings proxy(new CapsuleShape(.55f,.15f),RVec3(.8,.7,-1.5),Quat::sIdentity(),EMotionType::Dynamic,1);
  proxy.mFriction=friction;proxy.mRestitution=0;proxy.mLinearDamping=0;proxy.mAngularDamping=0;proxy.mAllowSleeping=mode<2;
  proxy.mAllowedDOFs=EAllowedDOFs::TranslationX|EAllowedDOFs::TranslationY|EAllowedDOFs::TranslationZ;
  proxy.mOverrideMassProperties=EOverrideMassProperties::CalculateInertia;proxy.mMassPropertiesOverride.mMass=60.0f;
  auto &bi=s.world.GetBodyInterface();auto a=bi.CreateAndAddBody(proxy,EActivation::Activate);s.ids.push_back(a);bi.SetLinearVelocity(a,Vec3(1.2f,0,0));
  BodyCreationSettings box(new BoxShape(Vec3(.25f,.4f,.25f)),RVec3(mode==1?1.60:1.25,.4,-1.5),Quat::sIdentity(),EMotionType::Dynamic,1);
  box.mFriction=friction;box.mRestitution=0;box.mLinearDamping=0;box.mAngularDamping=0;box.mAllowSleeping=mode<2;
  if(mode==2)box.mAllowedDOFs=proxy.mAllowedDOFs;
  box.mOverrideMassProperties=EOverrideMassProperties::CalculateInertia;box.mMassPropertiesOverride.mMass=12.0f;
  auto b=bi.CreateAndAddBody(box,EActivation::Activate);s.ids.push_back(b);bi.SetLinearVelocity(b,Vec3::sZero());
  contact.a=a;contact.b=b;s.world.SetContactListener(&contact);s.world.OptimizeBroadPhase();
 }
 ~R11World(){s.world.SetContactListener(nullptr);}
};
extern "C" void* livs_r11_phys_create_case(int mode){if(mode<0||mode>3)return nullptr;std::call_once(startup,start);return new R11World(mode);}
extern "C" void* livs_r11_phys_create(){return livs_r11_phys_create_case(0);}
extern "C" void livs_r11_phys_destroy(void*p){delete static_cast<R11World*>(p);}
extern "C" int livs_r11_phys_step(void*p){return p?static_cast<R11World*>(p)->s.step(2,1.f/120):1;}
extern "C" int livs_r11_phys_pose(void*p,int body,double out[7]){
 if(!p||!out||body<0||body>1)return 1;auto&s=static_cast<R11World*>(p)->s;auto id=s.ids[body];auto&bi=s.world.GetBodyInterface();auto pos=bi.GetPosition(id);auto q=bi.GetRotation(id);
 out[0]=1000.0*pos.GetX();out[1]=1000.0*pos.GetY();out[2]=1000.0*pos.GetZ();out[3]=q.GetX();out[4]=q.GetY();out[5]=q.GetZ();out[6]=q.GetW();
 for(int i=0;i<7;i++)if(!std::isfinite(out[i]))return 2;return 0;
}
extern "C" int livs_r11_phys_velocity(void*p,int body,double out[6]){
 if(!p||!out||body<0||body>1)return 1;auto&s=static_cast<R11World*>(p)->s;auto id=s.ids[body];auto&bi=s.world.GetBodyInterface();auto v=bi.GetLinearVelocity(id);auto a=bi.GetAngularVelocity(id);
 out[0]=1000.0*v.GetX();out[1]=1000.0*v.GetY();out[2]=1000.0*v.GetZ();out[3]=a.GetX();out[4]=a.GetY();out[5]=a.GetZ();
 for(int i=0;i<6;i++)if(!std::isfinite(out[i]))return 2;return 0;
}
extern "C" size_t livs_r11_phys_save(void*p,char*dst,size_t capacity){return p?livs_jolt_save(&static_cast<R11World*>(p)->s,dst,capacity):0;}
extern "C" int livs_r11_phys_load(void*p,const char*src,size_t size){return p?livs_jolt_load(&static_cast<R11World*>(p)->s,src,size):1;}
extern "C" int livs_r11_phys_contacts(void*p,unsigned out[2]){
 if(!p||!out)return 1;auto&c=static_cast<R11World*>(p)->contact;out[0]=c.added;out[1]=c.persisted;return 0;
}

// R12: bounded horizontal drive on constrained proxy, two physical substeps per native tick.
// No teleportation, no position correction, no input to the furniture box.
struct R12World {
 R10Listener contact;Scene s{0};
 explicit R12World(int mode){
  s.add(Vec3(3.25f,.5f,2.25f),RVec3(1.75,-.5,.25),false,.5f);
  s.add(Vec3(3.10f,.5f,1.425f),RVec3(8.10,-.5,1.425),false,.5f);
  BodyCreationSettings p(new CapsuleShape(.55f,.15f),RVec3(.8,.7,-1.5),Quat::sIdentity(),EMotionType::Dynamic,1);
  p.mFriction=.5f;p.mRestitution=0;p.mLinearDamping=0;p.mAngularDamping=0;p.mAllowSleeping=false;
  p.mAllowedDOFs=EAllowedDOFs::TranslationX|EAllowedDOFs::TranslationY|EAllowedDOFs::TranslationZ;
  p.mOverrideMassProperties=EOverrideMassProperties::CalculateInertia;p.mMassPropertiesOverride.mMass=60.f;
  auto& bi=s.world.GetBodyInterface();auto a=bi.CreateAndAddBody(p,EActivation::Activate);s.ids.push_back(a);
  auto b=s.add(Vec3(.25f,.4f,.25f),RVec3(mode==1?4.5:1.25,.4,-1.5),mode!=2,.5f,Vec3::sZero(),false);
  if(mode==2)s.ids.push_back(b);
  contact.a=a;contact.b=b;s.world.SetContactListener(&contact);s.world.OptimizeBroadPhase();
 }
 ~R12World(){s.world.SetContactListener(nullptr);}
};
extern "C" void* livs_r12_phys_create_case(int mode){if(mode<0||mode>2)return nullptr;std::call_once(startup,start);return new R12World(mode);}
extern "C" void* livs_r12_phys_create(){return livs_r12_phys_create_case(0);}
extern "C" void livs_r12_phys_destroy(void*p){delete static_cast<R12World*>(p);}
extern "C" int livs_r12_phys_step(void*p,double vx,double vz){
 if(!p||!std::isfinite(vx)||!std::isfinite(vz)||std::hypot(vx,vz)>1200.0)return 1;
 auto&w=*static_cast<R12World*>(p);auto&bi=w.s.world.GetBodyInterface();auto id=w.s.ids[0];w.contact.added=0;w.contact.persisted=0;
 // Proportional velocity drive: response time .12 s, force cap 600 N. Floor/contact remains actual solver.
 for(int k=0;k<2;++k){
  auto v=bi.GetLinearVelocity(id);Vec3 f(float((vx*.001-v.GetX())*500),0,float((vz*.001-v.GetZ())*500));
  float n=f.Length();if(n>600)f*=600/n;
  bi.AddForce(id,f,EActivation::Activate);
  if(w.s.step(1,1.f/120))return 2;
 }
 return 0;
}
extern "C" int livs_r12_phys_pose(void*p,int body,double out[7]){
 if(!p||!out||body<0||body>1)return 1;auto&s=static_cast<R12World*>(p)->s;auto id=s.ids[body];auto&bi=s.world.GetBodyInterface();auto pos=bi.GetPosition(id);auto q=bi.GetRotation(id);
 out[0]=1000.0*pos.GetX();out[1]=1000.0*pos.GetY();out[2]=1000.0*pos.GetZ();out[3]=q.GetX();out[4]=q.GetY();out[5]=q.GetZ();out[6]=q.GetW();
 for(int i=0;i<7;i++)if(!std::isfinite(out[i]))return 2;return 0;
}
extern "C" int livs_r12_phys_velocity(void*p,int body,double out[6]){
 if(!p||!out||body<0||body>1)return 1;auto&s=static_cast<R12World*>(p)->s;auto id=s.ids[body];auto&bi=s.world.GetBodyInterface();auto v=bi.GetLinearVelocity(id);auto a=bi.GetAngularVelocity(id);
 out[0]=1000.0*v.GetX();out[1]=1000.0*v.GetY();out[2]=1000.0*v.GetZ();out[3]=a.GetX();out[4]=a.GetY();out[5]=a.GetZ();
 for(int i=0;i<6;i++)if(!std::isfinite(out[i]))return 2;return 0;
}
extern "C" size_t livs_r12_phys_save(void*p,char*dst,size_t cap){return p?livs_jolt_save(&static_cast<R12World*>(p)->s,dst,cap):0;}
extern "C" int livs_r12_phys_load(void*p,const char*src,size_t size){if(!p)return 1;auto&w=*static_cast<R12World*>(p);w.contact.added=w.contact.persisted=0;return livs_jolt_load(&w.s,src,size);}
extern "C" int livs_r12_phys_contacts(void*p,unsigned out[2]){if(!p||!out)return 1;auto&c=static_cast<R12World*>(p)->contact;out[0]=c.added;out[1]=c.persisted;return 0;}
