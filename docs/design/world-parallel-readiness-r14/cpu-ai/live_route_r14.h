#ifndef LIVS_LIVE_ROUTE_R14_H
#define LIVS_LIVE_ROUTE_R14_H
#include <stdint.h>
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
/* occupancy[z*width+x]: 0 visible clear, 1 visible blocked, 2 unobserved this tick (memory retained).
   4-neighbor lattice; exactly 50mm resolution. Return 0 success, negative rejection.
   WAIT=(0,0): target reached or no candidate; caller distinguishes by position. */
void* livs_r14_route_create(void);
void livs_r14_route_destroy(void*);
int livs_r14_route_decide(void*,uint64_t tick,int x,int z,int tx,int tz,int width,int depth,const unsigned char* occupancy,int origin_x,int origin_z,int resolution,int out[2]);
int livs_r14_route_feedback(void*,uint64_t tick,int dx,int dz,int committed,int progress_mm);
size_t livs_r14_route_save(void*,char*,size_t);
int livs_r14_route_load(void*,const char*,size_t);
int livs_r14_route_identity(void*,const char* actor,const char* world,const char* branch,const char* lease);
/* out: A* plans, route cache hits, expanded nodes, map/path invalidations, blocked actual feedback, no-route waits. */
int livs_r14_route_stats(void*,uint64_t out[6]);
/* out: observation revisions, known cells, unknown cells, frontier plans, actual unknown-edge proposals, goal plans, cached no-route hits, currently visible cells. */
int livs_r14_route_observation_stats(void*,uint64_t out[8]);
/* out: current failed records, currently eligible, retry proposals, successful retry,
   blocked retry, endpoint transitions released, eligibility changes, hidden/unfresh suppressions. */
int livs_r14_route_temporal_stats(void*,uint64_t out[8]);
/* One durable task; original goal immutable. Deadline 0 means no deadline.
   Explore budget counts committed frontier movement; wait budget consecutive no-progress.
   Permission revision is monotonic, identical revision replays are idempotent. */
int livs_r14_route_set_task(void*,uint64_t task_id,int primary_x,int primary_z,int fallback_x,int fallback_z,int allow_fallback,uint64_t deadline_tick,unsigned max_explore_moves,unsigned max_wait_ticks);
int livs_r14_route_set_permission(void*,uint64_t task_id,uint64_t revision,int allow_fallback);
int livs_r14_route_active_goal(void*,int out[2]);
/* [id,mode,reason,primary explore,primary consecutive no-progress,resumes,
    fallback started,fallback arrived,primary completed,permission revision,deadline,pause tick].
   mode: 0 unconfigured,1 primary,2 paused,3 fallback,4 completed,5 expired.
   reason: 0 none,1 arrived,2 observed blocked,3 last blocked currently unknown,
   4 no route,5 exploration budget,6 wait budget,7 deadline,8 fallback reached,
   9 fallback not permitted,10 fallback unavailable. */
int livs_r14_route_task_status(void*,uint64_t out[12]);
#ifdef __cplusplus
}
#endif
#endif
