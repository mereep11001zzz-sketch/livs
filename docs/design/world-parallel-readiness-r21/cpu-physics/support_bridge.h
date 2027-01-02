#pragma once
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
void* livs_r21_support_create(void);
void livs_r21_support_destroy(void*);
int livs_r21_support_step(void*,double x_left,double cap_left_N,double x_right,double cap_right_N);
// Independent numerical convergence test; n must be [8,256]. Standard step=32.
int livs_r21_support_step_n(void*,double,double,double,double,int);
// See README for exact units/order.
int livs_r21_support_state(void*,double out[16]);
size_t livs_r21_support_save(void*,void*,size_t);
void* livs_r21_support_load(const void*,size_t);
#ifdef __cplusplus
}
#endif
