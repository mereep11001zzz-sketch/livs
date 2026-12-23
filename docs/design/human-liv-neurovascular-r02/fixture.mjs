function fixture(){
 const close=(x,y)=>Math.abs(x-y)<1e-9;
 const sum=(obj,key)=>Object.values(obj).reduce((s,x)=>s+x[key],0);
 // NX: synthetic transport only; numeric state artificial, units mL and mL O2 equivalent.
 const initial={A:{v:100,o:15},B:{v:50,o:5},C:{v:50,o:4}};
 function transfer(state,edges,dt){
  if(dt<0||!Number.isFinite(dt))throw Error("time");
  let ns=JSON.parse(JSON.stringify(state)),want={}; for(const e of edges){if(e.rate<0||!state[e.from]||!state[e.to]||e.from===e.to)throw Error("edge");want[e.from]=(want[e.from]||0)+e.rate*dt}
  for(const e of edges){const src=state[e.from],v=e.rate*dt*Math.min(1,src.v/(want[e.from]||1)),o=src.v>0?src.o*v/src.v:0;ns[e.from].v-=v;ns[e.to].v+=v;ns[e.from].o-=o;ns[e.to].o+=o}
  return ns
 }
 const edges=[{from:"A",to:"B",rate:36},{from:"A",to:"C",rate:18},{from:"B",to:"A",rate:12},{from:"C",to:"A",rate:6}];
 const one=transfer(initial,edges,1),shock=transfer(initial,edges,8);
 function oxygenBalance(state,exchange,metabolic){
  const after=JSON.parse(JSON.stringify(state));after.A.o+=exchange;after.B.o-=metabolic;
  if(after.B.o<0)throw Error("consumption underflow");
  return after
 }
 const oxy=oxygenBalance(one,3,2)
 const timeMs=(metres,velocity)=>{if(metres<0||velocity<=0)throw Error("invalid");return 1000*metres/velocity}
 function runEvents(tick,schedule){
   const arrived=schedule.filter(e=>e.arrive<=tick).sort((a,b)=>a.arrive-b.arrive||a.id.localeCompare(b.id));return arrived.map(x=>x.id)
 }
 const events=[{id:"2",arrive:12},{id:"1",arrive:12},{id:"3",arrive:25}];
 const invalid=fn=>{try{fn();return false}catch{return true}};
 const merged=(a,b)=>({v:a.v+b.v,o:a.o+b.o});
 const regionA={v:2,o:0.3},regionB={v:3,o:0.5};
 const result={
  FX01_volume_closed_loop:close(sum(initial,"v"),sum(one,"v")),
  FX02_oxygen_advected_conserved:close(sum(initial,"o"),sum(one,"o")),
  FX03_source_capped_under_high_demand:Object.values(shock).every(x=>x.v>=-1e-9&&x.o>=-1e-9)&&close(sum(initial,"v"),sum(shock,"v")),
  FX04_branch_volume_distribution:close(one.B.v,74)&&close(one.C.v,62),
  FX05_reverse_oxygen_role:close(one.B.o,5+36*.15-12*.1),
  FX06_exchange_consumption_net:close(sum(oxy,"o")-sum(one,"o"),1),
  FX07_capped_metabolic_negative:invalid(()=>oxygenBalance(one,0,100)),
  FX08_blood_volume_invalid_edge:invalid(()=>transfer(initial,[{from:"A",to:"A",rate:2}],1)),
  FX09_conduction_distance_ms:close(timeMs(.5,50),10)&&close(timeMs(1,50),20),
  FX10_conduction_invalid_speed:invalid(()=>timeMs(1,0)),
  FX11_deterministic_arrival:JSON.stringify(runEvents(12,events))==='["1","2"]',
  FX12_save_resume_queue:JSON.stringify(runEvents(25,JSON.parse(JSON.stringify(events))))===JSON.stringify(runEvents(25,events)),
  FX13_lod_preserves_volume_oxygen:close(merged(regionA,regionB).v,5)&&close(merged(regionA,regionB).o,.8),
  FX14_cardio_unit_bpm_ml_to_L:close(70*70/1000,4.9),
 };
 if(!Object.values(result).every(Boolean))throw Error(JSON.stringify(result));
 return {status:"SYNTHETIC_ONLY",passed:Object.values(result).filter(Boolean).length,tests:result,example:{start:initial,after:one,high_demand:shock,oxygen_exchange:oxy},not_verified:["real blood flow","actual human nerve positions and velocities","skin sensory thresholds","NPC/character movement","game runtime","performance"]};
}
console.log(JSON.stringify(fixture(),null,2));

