#ifndef LIVS_LIVE_ROUTE_R13_H
#define LIVS_LIVE_ROUTE_R13_H
#include <stdint.h>
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
/* occupancy[z*width+x]: 0 visible clear, 1 visible blocked, 2 unobserved this tick (memory retained).
   4-neighbor lattice; exactly 50mm resolution. Return 0 success, negative rejection.
   WAIT=(0,0): target reached or no candidate; caller distinguishes by position. */
void* livs_r13_route_create(void);
void livs_r13_route_destroy(void*);
int livs_r13_route_decide(void*,uint64_t tick,int x,int z,int tx,int tz,int width,int depth,const unsigned char* occupancy,int origin_x,int origin_z,int resolution,int out[2]);
int livs_r13_route_feedback(void*,uint64_t tick,int dx,int dz,int committed,int progress_mm);
size_t livs_r13_route_save(void*,char*,size_t);
int livs_r13_route_load(void*,const char*,size_t);
int livs_r13_route_identity(void*,const char* actor,const char* world,const char* branch,const char* lease);
/* out: A* plans, route cache hits, expanded nodes, map/path invalidations, blocked actual feedback, no-route waits. */
int livs_r13_route_stats(void*,uint64_t out[6]);
/* out: observation revisions, known cells, unknown cells, frontier plans, actual unknown-edge proposals, goal plans, cached no-route hits, currently visible cells. */
int livs_r13_route_observation_stats(void*,uint64_t out[8]);
/* out: current failed records, currently eligible, retry proposals, successful retry,
   blocked retry, endpoint transitions released, eligibility changes, hidden/unfresh suppressions. */
int livs_r13_route_temporal_stats(void*,uint64_t out[8]);
#ifdef __cplusplus
}
#endif
#endif
