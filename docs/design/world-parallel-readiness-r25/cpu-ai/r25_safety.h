#pragma once
#include <stdint.h>
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
void* livs_r25_safety_create(void);
void livs_r25_safety_destroy(void*);
int livs_r25_safety_configure(void*,uint64_t object,uint64_t session,uint64_t baseline,uint64_t a1,uint64_t g1,uint64_t l1,uint64_t a2,uint64_t g2,uint64_t l2,uint64_t max_down_mm_s,uint64_t max_brake_mN,uint64_t max_impact_uJ);
int livs_r25_safety_observe(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t baseline,uint64_t revision,int route,int consent1,int consent2,int contact1,int contact2,int ground1,int ground2,int transfer1,int transfer2,int predicted_feasible,int supported,int settled);
int livs_r25_safety_can_lift(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t baseline,uint64_t actor,uint64_t grant,uint64_t lease);
int livs_r25_safety_can_move(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t baseline,uint64_t revision,uint64_t actor,uint64_t grant,uint64_t lease);
int livs_r25_safety_can_protect(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t baseline,uint64_t actor,uint64_t grant,uint64_t lease,int mode,uint64_t requested_brake_mN,uint64_t requested_down_mm_s);
int livs_r25_safety_sample(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t baseline,uint64_t revision,int mode,int64_t actual_work_uJ,uint64_t actual_brake_mN,uint64_t actual_down_mm_s,uint64_t actual_impact_uJ,int swept_clear,int stable);
int livs_r25_safety_status(void*,uint64_t object,uint64_t session,uint64_t out[16]);
size_t livs_r25_safety_save(void*,char*,size_t);
int livs_r25_safety_load(void*,const char*,size_t);
#ifdef __cplusplus
}
#endif
