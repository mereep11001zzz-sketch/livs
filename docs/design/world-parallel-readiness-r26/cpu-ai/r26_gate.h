#pragma once
#include <stdint.h>
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
void* livs_r26_gate_create(void);
void livs_r26_gate_destroy(void*);
int livs_r26_gate_configure(void*,uint64_t object,uint64_t session,uint64_t baseline,uint64_t a1,uint64_t g1,uint64_t l1,uint64_t a2,uint64_t g2,uint64_t l2,uint64_t weight_mN,uint64_t max_onset_um_s,uint64_t max_close_um_s,uint64_t max_compression_um,uint64_t peakL_mN,uint64_t peakR_mN,uint64_t required_transfer_ticks,uint64_t max_bench_peak_mN,uint64_t max_bench_onset_um_s);
int livs_r26_gate_observe(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t baseline,uint64_t revision,int route,int consent1,int consent2,int geomL,int geomR,int groundL,int groundR,int predicted,int r25_mode);
int livs_r26_gate_can_lift(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t baseline,uint64_t actor,uint64_t grant,uint64_t lease);
int livs_r26_gate_can_move(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t baseline,uint64_t revision,uint64_t actor,uint64_t grant,uint64_t lease);
int livs_r26_gate_can_protect(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t baseline,uint64_t actor,uint64_t grant,uint64_t lease,int mode);
int livs_r26_gate_sample(void*,uint64_t tick,uint64_t object,uint64_t session,uint64_t baseline,uint64_t revision,int mode,const uint64_t onset_count[2],const uint64_t onset_um_s[2],const uint64_t impulse_uNs[2],const uint64_t compression_um[2],const uint64_t peak_mN[2],const uint64_t bench_impulse_uNs[2],const int64_t end_closing_um_s[2],const int end_contact[2],int support_ready,int lowered,int r25_post_mode,const uint64_t bench_onset_count[2],const uint64_t bench_onset_um_s[2],uint64_t bench_peak_mN,const int bench_last[2],uint64_t bench_endpoint_mN);
int livs_r26_gate_status(void*,uint64_t object,uint64_t session,uint64_t out[24]);
size_t livs_r26_gate_save(void*,char*,size_t);
int livs_r26_gate_load(void*,const char*,size_t);
#ifdef __cplusplus
}
#endif
