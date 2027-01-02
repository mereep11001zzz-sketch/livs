#pragma once
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
void* livs_r26_create(const double cfg[10],const double starts[4],const double* rects4,size_t nrects);
int livs_r26_step(void*,const double cmd[17]);
int livs_r26_step_n(void*,const double cmd[17],int);
int livs_r26_state(void*,double out[136]);
size_t livs_r26_save(void*,void*,size_t);
void* livs_r26_load(const void*,size_t);
void livs_r26_destroy(void*);
#ifdef __cplusplus
}
#endif
