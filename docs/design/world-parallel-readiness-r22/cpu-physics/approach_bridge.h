#pragma once
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
void* livs_r22_create(double com_x,double ax,double az,double bx,double bz,const double* rects4,size_t nrects);
int livs_r22_step(void*,const double cmd[12]);
int livs_r22_step_n(void*,const double cmd[12],int n);
int livs_r22_state(void*,double out[40]);
size_t livs_r22_save(void*,void*,size_t);
void* livs_r22_load(const void*,size_t);
void livs_r22_destroy(void*);
#ifdef __cplusplus
}
#endif
