#ifndef LIVS_LIVE_ROUTE_R11_H
#define LIVS_LIVE_ROUTE_R11_H
#include <stdint.h>
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
/* occupancy[z*width+x]: 0 observed clear, 1 observed blocked, 2 unknown.
   4-neighbor lattice; exactly 50mm resolution. Return 0 success, negative rejection.
   WAIT=(0,0): target reached or no candidate; caller distinguishes by position. */
void* livs_route_create(void);
void livs_route_destroy(void*);
int livs_route_decide(void*,uint64_t tick,int x,int z,int tx,int tz,int width,int depth,const unsigned char* occupancy,int origin_x,int origin_z,int resolution,int out[2]);
int livs_route_feedback(void*,uint64_t tick,int dx,int dz,int committed,int progress_mm);
size_t livs_route_save(void*,char*,size_t);
int livs_route_load(void*,const char*,size_t);
int livs_route_identity(void*,const char* actor,const char* world,const char* branch,const char* lease);
/* out: A* plans, route cache hits, expanded nodes, map/path invalidations, blocked actual feedback, no-route waits. */
int livs_route_stats(void*,uint64_t out[6]);
#ifdef __cplusplus
}
#endif
#endif
