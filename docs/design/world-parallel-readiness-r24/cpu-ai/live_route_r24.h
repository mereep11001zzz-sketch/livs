#ifndef LIVS_LIVE_ROUTE_R24_H
#define LIVS_LIVE_ROUTE_R24_H
#include <stdint.h>
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
/* occupancy[z*width+x]: 0 visible clear, 1 visible blocked, 2 unobserved this tick (memory retained).
   4-neighbor lattice; exactly 50mm resolution. Return 0 success, negative rejection.
   WAIT=(0,0): target reached or no candidate; caller distinguishes by position. */
void* livs_r24_route_create(void);
void livs_r24_route_destroy(void*);
int livs_r24_route_decide(void*,uint64_t tick,int x,int z,int tx,int tz,int width,int depth,const unsigned char* occupancy,int origin_x,int origin_z,int resolution,int out[2]);
int livs_r24_route_feedback(void*,uint64_t tick,int dx,int dz,int committed,int progress_mm);
size_t livs_r24_route_save(void*,char*,size_t);
int livs_r24_route_load(void*,const char*,size_t);
int livs_r24_route_identity(void*,const char* actor,const char* world,const char* branch,const char* lease);
/* out: A* plans, route cache hits, expanded nodes, map/path invalidations, blocked actual feedback, no-route waits. */
int livs_r24_route_stats(void*,uint64_t out[6]);
/* out: observation revisions, known cells, unknown cells, frontier plans, actual unknown-edge proposals, goal plans, cached no-route hits, currently visible cells. */
int livs_r24_route_observation_stats(void*,uint64_t out[8]);
/* out: current failed records, currently eligible, retry proposals, successful retry,
   blocked retry, endpoint transitions released, eligibility changes, hidden/unfresh suppressions. */
int livs_r24_route_temporal_stats(void*,uint64_t out[8]);
/* One durable task; original goal immutable. Deadline 0 means no deadline.
   Explore budget counts committed frontier movement; wait budget consecutive no-progress.
   Permission revision is monotonic, identical revision replays are idempotent. */
int livs_r24_route_set_task(void*,uint64_t task_id,int primary_x,int primary_z,int fallback_x,int fallback_z,int allow_fallback,uint64_t deadline_tick,unsigned max_explore_moves,unsigned max_wait_ticks);
int livs_r24_route_set_permission(void*,uint64_t task_id,uint64_t revision,int allow_fallback);
int livs_r24_route_active_goal(void*,int out[2]);
/* [id,mode,reason,primary explore,primary consecutive no-progress,resumes,
    fallback started,fallback arrived,primary completed,permission revision,deadline,pause tick].
   mode: 0 unconfigured,1 primary,2 paused,3 fallback,4 completed,5 expired.
   reason: 0 none,1 arrived,2 observed blocked,3 last blocked currently unknown,
   4 no route,5 exploration budget,6 wait budget,7 deadline,8 fallback reached,
   9 fallback not permitted,10 fallback unavailable. */
int livs_r24_route_task_status(void*,uint64_t out[12]);
/* Scheduler: set_task adds a stable task ID; policy defaults priority=0, ordinary.
   select called before decide; repeat same tick is idempotent. 
   Higher priority wins; ties earlier deadline, then smaller id. Important active task
   cannot be displaced without one explicit consultation resolution. */
int livs_r24_route_set_priority(void*,uint64_t id,uint64_t revision,int priority,int important);
int livs_r24_route_select(void*,uint64_t tick);
int livs_r24_route_active_primary(void*,int out[2]);
int livs_r24_route_task_status_id(void*,uint64_t id,uint64_t out[12]);
/* active id, count, consultation current id, proposed id, epoch, emitted count, completed, expired. */
int livs_r24_route_schedule_status(void*,uint64_t out[8]);
int livs_r24_route_resolve_consult(void*,uint64_t epoch,int approve);
int livs_r24_route_set_effect(void*,uint64_t id,int required);
int livs_r24_route_set_effect_permission(void*,uint64_t id,uint64_t rev,int allow);
int livs_r24_route_can_effect(void*,uint64_t id,uint64_t tick);
int livs_r24_route_commit_effect(void*,uint64_t id,uint64_t tick,uint64_t receipt);
int livs_r24_route_effect_status(void*,uint64_t id,uint64_t out[6]);
/* 60 physical ticks/real second. 1 world quantum=1/185 world second.
   Each authoritative tick adds exactly 24 q. No per-frame or task-driven clock.
   Clock binding is explicit and one-time; sync requires exact next tick or same. */
int livs_r24_route_clock_bind(void*,uint64_t physical_tick,uint64_t world_q);
int livs_r24_route_clock_sync(void*,uint64_t physical_tick);
int livs_r24_route_clock_status(void*,uint64_t out[4]);
/* Immutable window [open,close); duration is executed world q, resource reservation ID.
   close=0 means no window end. effect_step consumes 24 q only for authorized committed action. */
int livs_r24_route_set_window(void*,uint64_t id,uint64_t open_q,uint64_t close_q,uint64_t duration_q,uint64_t resource_id);
int livs_r24_route_begin_effect(void*,uint64_t id,uint64_t physical_tick);
int livs_r24_route_effect_step(void*,uint64_t id,uint64_t physical_tick,int committed);
int livs_r24_route_window_status(void*,uint64_t id,uint64_t out[8]);
/* Synthetic civil calendar candidate: 365-day year, month table, no leap,
   epoch 2301-01-01 00:00 standard. Offset is a signed minute count.
   Conversion never mutates world clock or scheduler. from_q includes sub_q 0..184. */
int livs_r24_route_civil_to_q(int year,int month,int day,int hour,int minute,int second,int offset_minutes,uint64_t*out);
int livs_r24_route_civil_from_q(uint64_t q,int offset_minutes,int out[7]);
/* Occurrence immutable ID and calendar/zone revision. Close is admission cutoff.
   policy0 deny all after close; policy1 only an existing reservation admitted
   before close may finish until close+grace, exclusive. No new admission. */
int livs_r24_route_set_occurrence(void*,uint64_t task_id,uint64_t occurrence_id,uint64_t calendar_rev,uint64_t zone_rev,int venue_offset_minutes,const int open_local[6],const int close_local[6],uint64_t duration_q,uint64_t resource_id,int inflight_policy,uint64_t grace_q);
int livs_r24_route_occurrence_status(void*,uint64_t task_id,uint64_t out[8]);
/* Binding is an immutable task+occurrence+object+grant+lease tuple.
   Booking is calendar-only. A physical hold belongs to one Liv and persists
   until exact release. A successor cannot borrow prior object movement. */
int livs_r24_route_set_binding(void*,uint64_t task_id,uint64_t object_id,uint64_t grant_id,uint64_t lease_epoch);
int livs_r24_route_book_bound(void*,uint64_t task_id,uint64_t tick,uint64_t object_id,uint64_t grant_id,uint64_t lease_epoch);
int livs_r24_route_begin_bound(void*,uint64_t task_id,uint64_t tick,uint64_t object_id,uint64_t grant_id,uint64_t lease_epoch,const int64_t pose_mm[3],uint64_t baseline_receipt);
int livs_r24_route_can_bound(void*,uint64_t task_id,uint64_t tick,uint64_t object_id,uint64_t grant_id,uint64_t lease_epoch);
int livs_r24_route_bound_step(void*,uint64_t task_id,uint64_t tick,uint64_t object_id,uint64_t grant_id,uint64_t lease_epoch,int committed);
int livs_r24_route_commit_bound(void*,uint64_t task_id,uint64_t tick,uint64_t object_id,uint64_t grant_id,uint64_t lease_epoch,uint64_t baseline_receipt,uint64_t receipt);
int livs_r24_route_release_bound(void*,uint64_t task_id,uint64_t tick,uint64_t object_id,uint64_t grant_id,uint64_t lease_epoch);
int livs_r24_route_binding_status(void*,uint64_t task_id,uint64_t out[10],int64_t pose_mm[3]);
typedef struct {uint64_t actor,task,instance,slot,grant,lease,deadline_q,ready,request_id;} livs_r24_slot_request;
typedef struct {int code;uint64_t token;} livs_r24_slot_result;
void* livs_r24_slot_create(void);
void livs_r24_slot_destroy(void*);
int livs_r24_slot_bind_clock(void*,uint64_t tick,uint64_t q);
int livs_r24_slot_sync(void*,uint64_t tick);
int livs_r24_slot_clock_status(void*,uint64_t out[4]);
int livs_r24_slot_register(void*,uint64_t instance,uint64_t slot);
int livs_r24_slot_plan(void*,uint64_t actor,uint64_t task,uint64_t instance,uint64_t slot,uint64_t grant,uint64_t lease,int important,uint64_t deadline_q);
int livs_r24_slot_alternative(void*,uint64_t tick,uint64_t actor,uint64_t task,uint64_t instance,uint64_t slot,uint64_t grant,uint64_t lease,uint64_t deadline_q);
int livs_r24_slot_resolve(void*,uint64_t tick,uint64_t actor,uint64_t epoch,int approve);
int livs_r24_slot_plan_status(void*,uint64_t actor,uint64_t out[12]);
int livs_r24_slot_claim(void*,uint64_t tick,const livs_r24_slot_request*,livs_r24_slot_result*);
int livs_r24_slot_batch(void*,uint64_t tick,uint64_t batch_id,const livs_r24_slot_request*,size_t n,livs_r24_slot_result*);
int livs_r24_slot_can_use(void*,uint64_t tick,uint64_t actor,uint64_t task,uint64_t instance,uint64_t slot,uint64_t grant,uint64_t lease);
int livs_r24_slot_release(void*,uint64_t tick,uint64_t actor,uint64_t task,uint64_t instance,uint64_t slot,uint64_t grant,uint64_t lease);
int livs_r24_slot_status(void*,uint64_t instance,uint64_t slot,uint64_t out[8]);
int livs_r24_slot_observe(void*,uint64_t actor,uint64_t instance,uint64_t slot,int visible,int observed_busy,uint64_t out[2]);
size_t livs_r24_slot_save(void*,char*,size_t);
int livs_r24_slot_load(void*,const char*,size_t);
/* Cooperative policy is separate from exclusive-slot authority. Native must choose
   one policy per instance/slot. Flags are authoritative post-physical evidence,
   never inferred by the coordinator itself. Shared object pose is mm. */
void* livs_r24_coop_create(void);
void livs_r24_coop_destroy(void*);
int livs_r24_coop_bind_clock(void*,uint64_t tick,uint64_t q);
int livs_r24_coop_sync(void*,uint64_t tick);
int livs_r24_coop_clock_status(void*,uint64_t out[4]);
int livs_r24_coop_register(void*,uint64_t instance,uint64_t slot,uint64_t capacity,uint64_t min_contributors);
int livs_r24_coop_invite(void*,uint64_t tick,uint64_t instance,uint64_t slot,uint64_t session,uint64_t actor,uint64_t grant,uint64_t lease,uint64_t deadline_q);
int livs_r24_coop_consent(void*,uint64_t tick,uint64_t instance,uint64_t slot,uint64_t session,uint64_t actor,uint64_t grant,uint64_t lease,int accept);
int livs_r24_coop_begin(void*,uint64_t tick,uint64_t instance,uint64_t slot,uint64_t session,uint64_t actor,uint64_t grant,uint64_t lease,uint64_t baseline_id,int64_t x,int64_t z);
int livs_r24_coop_can_use(void*,uint64_t tick,uint64_t instance,uint64_t slot,uint64_t session,uint64_t actor,uint64_t grant,uint64_t lease);
int livs_r24_coop_step(void*,uint64_t tick,uint64_t instance,uint64_t slot,uint64_t session,uint64_t actor,uint64_t grant,uint64_t lease,int contact,int drive);
int livs_r24_coop_contribute(void*,uint64_t tick,uint64_t instance,uint64_t slot,uint64_t session,uint64_t actor,uint64_t grant,uint64_t lease,uint64_t baseline_id,uint64_t receipt_id);
int livs_r24_coop_commit(void*,uint64_t tick,uint64_t instance,uint64_t slot,uint64_t session,uint64_t baseline_id,uint64_t outcome_receipt,int64_t x,int64_t z);
int livs_r24_coop_release(void*,uint64_t tick,uint64_t instance,uint64_t slot,uint64_t session,uint64_t actor,uint64_t grant,uint64_t lease);
int livs_r24_coop_status(void*,uint64_t instance,uint64_t slot,uint64_t session,uint64_t out[12]);
int livs_r24_coop_actor_status(void*,uint64_t instance,uint64_t slot,uint64_t session,uint64_t actor,uint64_t out[12]);
int livs_r24_coop_observe(void*,uint64_t actor,uint64_t instance,uint64_t slot,int visible,int observed_busy,uint64_t out[2]);
size_t livs_r24_coop_save(void*,char*,size_t);
int livs_r24_coop_load(void*,const char*,size_t);
/* Synchronized support: exactly two bound participants. Reaction mN. */
void* livs_r24_sync_create(void);
void livs_r24_sync_destroy(void*);
int livs_r24_sync_bind_clock(void*,uint64_t tick,uint64_t q);
int livs_r24_sync_sync(void*,uint64_t tick);
int livs_r24_sync_clock_status(void*,uint64_t out[4]);
int livs_r24_sync_register(void*,uint64_t instance,uint64_t slot);
int livs_r24_sync_invite(void*,uint64_t tick,uint64_t instance,uint64_t slot,uint64_t session,uint64_t actor,uint64_t grant,uint64_t lease,uint64_t cap_mN,uint64_t deadline_q);
int livs_r24_sync_consent(void*,uint64_t tick,uint64_t instance,uint64_t slot,uint64_t session,uint64_t actor,uint64_t grant,uint64_t lease,int accept);
int livs_r24_sync_begin(void*,uint64_t tick,uint64_t instance,uint64_t slot,uint64_t session,uint64_t actor,uint64_t grant,uint64_t lease,uint64_t baseline,int64_t x,int64_t z);
int livs_r24_sync_can_use(void*,uint64_t tick,uint64_t instance,uint64_t slot,uint64_t session,uint64_t actor,uint64_t grant,uint64_t lease);
int livs_r24_sync_sample(void*,uint64_t tick,uint64_t instance,uint64_t slot,uint64_t session,uint64_t baseline,uint64_t actor1,uint64_t grant1,uint64_t lease1,uint64_t actor2,uint64_t grant2,uint64_t lease2,int contact1,int contact2,uint64_t reaction1_mN,uint64_t reaction2_mN,uint64_t bench_mN,int geometry_ok,int physical_advance);
int livs_r24_sync_contribute(void*,uint64_t tick,uint64_t instance,uint64_t slot,uint64_t session,uint64_t actor,uint64_t grant,uint64_t lease,uint64_t baseline,uint64_t receipt);
int livs_r24_sync_commit(void*,uint64_t tick,uint64_t instance,uint64_t slot,uint64_t session,uint64_t baseline,uint64_t outcome_receipt);
int livs_r24_sync_release(void*,uint64_t tick,uint64_t instance,uint64_t slot,uint64_t session,uint64_t actor,uint64_t grant,uint64_t lease);
int livs_r24_sync_status(void*,uint64_t instance,uint64_t slot,uint64_t session,uint64_t out[12]);
int livs_r24_sync_actor_status(void*,uint64_t instance,uint64_t slot,uint64_t session,uint64_t actor,uint64_t out[12]);
int livs_r24_sync_progress(void*,uint64_t instance,uint64_t slot,uint64_t session,uint64_t out[4]);
size_t livs_r24_sync_save(void*,char*,size_t);
int livs_r24_sync_load(void*,const char*,size_t);
/* Generic observed grasp choice: actor-major path status/cost, 0 known clear,
   1 known blocked, 2 unknown. Return 0 chosen, 1 defer, negative invalid. */
int livs_r24_grasp_choose(int com_mm,uint64_t weight_mN,const int *material_mm,size_t count,const uint64_t cap_mN[2],const unsigned char *path_status,const uint64_t *path_cost_mm,int out_index[2],uint64_t out_reaction_mN[2]);
/* Contact proof is current-tick and actor/object/session/grant/lease/point-specific. */
void* livs_r24_grasp_create(void);
void livs_r24_grasp_destroy(void*);
int livs_r24_grasp_bind_clock(void*,uint64_t tick,uint64_t q);
int livs_r24_grasp_sync(void*,uint64_t tick);
int livs_r24_grasp_clock_status(void*,uint64_t out[4]);
int livs_r24_grasp_bind(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t actor,uint64_t grant,uint64_t lease,int material_mm,uint64_t deadline_q);
int livs_r24_grasp_contact(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t actor,uint64_t grant,uint64_t lease,int measured_material_mm,int actual_contact,uint64_t receipt);
int livs_r24_grasp_can_support(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t actor,uint64_t grant,uint64_t lease,uint64_t receipt);
int livs_r24_grasp_release(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t actor,uint64_t grant,uint64_t lease);
/* out actor, object, session, grant, lease, material_mm signed bits,
   deadline_q, last_contact_tick, last_contact_receipt, current-contact-valid. */
int livs_r24_grasp_status(void*,uint64_t actor,uint64_t out[10]);
size_t livs_r24_grasp_save(void*,char*,size_t);
int livs_r24_grasp_load(void*,const char*,size_t);
/* Actual grounded support mode: configure immutable object load and tolerance
   before begin. Legacy default sample API only for unconfigured test sessions. */
int livs_r24_sync_configure(void*,uint64_t tick,uint64_t instance,uint64_t slot,uint64_t session,uint64_t weight_mN,uint64_t tolerance_mN,uint64_t required_ticks);
int livs_r24_sync_config_status(void*,uint64_t instance,uint64_t slot,uint64_t session,uint64_t out[4]);
int livs_r24_sync_sample_grounded(void*,uint64_t tick,uint64_t instance,uint64_t slot,uint64_t session,uint64_t baseline,uint64_t actor1,uint64_t grant1,uint64_t lease1,uint64_t actor2,uint64_t grant2,uint64_t lease2,int contact1,int contact2,uint64_t reaction1_mN,uint64_t reaction2_mN,uint64_t bench_mN,int geometry_ok,int physical_advance,int grounded1,int grounded2,int transfer1,int transfer2);
/* R24 same-object collaborative carrying. Coordinates signed mm; force mN.
   Observed status: 0 clear,1 blocked,2 unknown. Evidence flags 0 false,1 true,2 unknown.
   Hold permission remains separate from horizontal route permission. */
void* livs_r24_carry_create(void);
void livs_r24_carry_destroy(void*);
int livs_r24_carry_bind_clock(void*,uint64_t tick,uint64_t q);
int livs_r24_carry_sync(void*,uint64_t tick);
int livs_r24_carry_clock_status(void*,uint64_t out[4]);
int livs_r24_carry_configure(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t weight_mN,uint64_t tol_mN,uint64_t required_settle_ticks,int64_t start_x_mm,int64_t start_z_mm,int64_t goal_x_mm,int64_t goal_z_mm,uint64_t goal_tol_mm);
int livs_r24_carry_invite(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t actor,uint64_t grant,uint64_t lease,uint64_t cap_mN,uint64_t deadline_q);
int livs_r24_carry_consent(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t actor,uint64_t grant,uint64_t lease,int accept);
int livs_r24_carry_begin(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t actor,uint64_t grant,uint64_t lease,uint64_t baseline,int64_t actual_x_mm,int64_t actual_z_mm);
int livs_r24_carry_plan(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t baseline,uint64_t revision,int observed_status,int64_t target_x_mm,int64_t target_z_mm);
int livs_r24_carry_can_support(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t actor,uint64_t grant,uint64_t lease);
int livs_r24_carry_can_use(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t actor,uint64_t grant,uint64_t lease,uint64_t revision);
int livs_r24_carry_sample(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t baseline,uint64_t revision,uint64_t actor1,uint64_t grant1,uint64_t lease1,uint64_t actor2,uint64_t grant2,uint64_t lease2,int contact1,int contact2,uint64_t reaction1_mN,uint64_t reaction2_mN,uint64_t bench_mN,int geom,int stable,int grounded1,int grounded2,int transfer1,int transfer2,int actual_swept_clear,int settled,int64_t actual_x_mm,int64_t actual_z_mm);
int livs_r24_carry_contribute(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t actor,uint64_t grant,uint64_t lease,uint64_t baseline,uint64_t receipt);
int livs_r24_carry_commit(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t baseline,uint64_t outcome);
int livs_r24_carry_release(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t actor,uint64_t grant,uint64_t lease);
int livs_r24_carry_status(void*,uint64_t object,uint64_t session,uint64_t out[16]);
int livs_r24_carry_actor_status(void*,uint64_t object,uint64_t session,uint64_t actor,uint64_t out[12]);
int livs_r24_carry_pose_status(void*,uint64_t object,uint64_t session,int64_t out[6]);
int livs_r24_carry_plan_status(void*,uint64_t object,uint64_t session,uint64_t out[5]);
int livs_r24_carry_config_status(void*,uint64_t object,uint64_t session,uint64_t out[4]);
size_t livs_r24_carry_save(void*,char*,size_t);
int livs_r24_carry_load(void*,const char*,size_t);
#ifdef __cplusplus
}
#endif
#endif
