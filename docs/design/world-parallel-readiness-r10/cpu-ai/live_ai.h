#ifndef LIVS_AI_LIVE_R10_H
#define LIVS_AI_LIVE_R10_H
#include <stdint.h>
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Return 0 on success/idempotent retry, negative on rejection. */
void* livs_ai_create(void);
void* livs_ai_create_mode(int learning);
void livs_ai_destroy(void*);
int livs_ai_decide(void*,uint64_t tick,int x,int z,int target_x,int target_z,int blocked_mask,int out[2]);
int livs_ai_feedback(void*,uint64_t tick,int dx,int dz,int committed,int progress_mm);
size_t livs_ai_save(void*,char*,size_t);
int livs_ai_load(void*,const char*,size_t);
int livs_ai_identity(void*,const char* actor,const char* world,const char* branch,const char* lease);
#ifdef __cplusplus
}
#endif
#endif
