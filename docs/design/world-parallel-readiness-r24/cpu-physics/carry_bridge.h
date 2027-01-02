#pragma once
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
void* livs_r24_create(const double cfg[10],const double starts[4],const double* rects4,size_t nrects);
int livs_r24_step(void*,const double cmd[16]);
int livs_r24_step_n(void*,const double cmd[16],int);
int livs_r24_state(void*,double out[92]);
size_t livs_r24_save(void*,void*,size_t);
void* livs_r24_load(const void*,size_t);
void livs_r24_destroy(void*);
#ifdef __cplusplus
}
#endif
