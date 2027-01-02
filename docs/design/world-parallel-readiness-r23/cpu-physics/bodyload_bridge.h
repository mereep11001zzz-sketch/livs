#pragma once
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
void* livs_r23_create(const double cfg[10],const double starts[4],const double* rects4,size_t nrects);
int livs_r23_step(void*,const double cmd[12]);
int livs_r23_step_n(void*,const double cmd[12],int);
int livs_r23_state(void*,double out[64]);
size_t livs_r23_save(void*,void*,size_t);
void* livs_r23_load(const void*,size_t);
void livs_r23_destroy(void*);
#ifdef __cplusplus
}
#endif
