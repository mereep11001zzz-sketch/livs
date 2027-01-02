#pragma once
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
/* R09 benign household box; native coordinate in mm; step is 1/60s, two solver substeps.
   The caller owns the world clock, authorization and ID, not this diagnostic backend. */
void* livs_jolt_create(void);
void livs_jolt_destroy(void*);
int livs_jolt_step(void*);
int livs_jolt_pose(void*,double out[7]); /* x,y,z mm; xyzw quaternion */
int livs_jolt_velocity(void*,double out[6]); /* mm/s; rad/s */
size_t livs_jolt_save(void*,char*,size_t); /* query count with NULL; binary */
int livs_jolt_load(void*,const char*,size_t);
#ifdef __cplusplus
}
#endif

#ifdef __cplusplus
extern "C" {
#endif
/* R10 two dynamic household boxes. Native clock and ownership remain with caller. */
void* livs_r10_phys_create(void);
void* livs_r10_phys_create_case(int test_case); /* 0 real floor; 1 separated; 2 elastic; 3 inelastic */
void livs_r10_phys_destroy(void*);
int livs_r10_phys_step(void*);
int livs_r10_phys_pose(void*,int body,double out[7]);
int livs_r10_phys_velocity(void*,int body,double out[6]);
size_t livs_r10_phys_save(void*,char*,size_t);
int livs_r10_phys_load(void*,const char*,size_t);
int livs_r10_phys_contacts(void*,unsigned out[2]); /* diagnostics only: added, persisted dynamic pairs */
#ifdef __cplusplus
}
#endif

#ifdef __cplusplus
extern "C" {
#endif
/* R11 reciprocal contact of upright translational person proxy and dynamic household box. */
void* livs_r11_phys_create(void);
void* livs_r11_phys_create_case(int mode); /* 0 native; 1 separated; 2 frictionless constrained analytic; 3 frictionless free box */
void livs_r11_phys_destroy(void*);
int livs_r11_phys_step(void*);
int livs_r11_phys_pose(void*,int body,double out[7]);
int livs_r11_phys_velocity(void*,int body,double out[6]);
size_t livs_r11_phys_save(void*,char*,size_t);
int livs_r11_phys_load(void*,const char*,size_t);
int livs_r11_phys_contacts(void*,unsigned out[2]); /* diagnostics only */
#ifdef __cplusplus
}
#endif

#ifdef __cplusplus
extern "C" {
#endif
/* R12 constrained upright proxy, command is desired horizontal velocity in mm/s.
   No input persists outside this tick. Physical forces are bounded; not a human controller. */
void* livs_r12_phys_create(void);
void* livs_r12_phys_create_case(int mode);
void livs_r12_phys_destroy(void*);
int livs_r12_phys_step(void*,double desired_vx_mm_s,double desired_vz_mm_s);
int livs_r12_phys_pose(void*,int body,double out[7]);
int livs_r12_phys_velocity(void*,int body,double out[6]);
size_t livs_r12_phys_save(void*,char*,size_t);
int livs_r12_phys_load(void*,const char*,size_t);
int livs_r12_phys_contacts(void*,unsigned out[2]);
#ifdef __cplusplus
}
#endif

#ifdef __cplusplus
extern "C" {
#endif
/* R13 configurable benign obstacle arena. All coordinates in mm; no teleport command.
   mode 0 dynamic box, 1 static box, 2 constrained translation dynamic box. Same floor and physical shapes.
   A checkpoint is bound to its creation geometry. Native actor and this proxy are separate entities. */
void* livs_r13_phys_create_case(int mode,double proxy_x_mm,double proxy_z_mm,double box_x_mm,double box_z_mm);
void livs_r13_phys_destroy(void*);
int livs_r13_phys_step(void*,double desired_vx_mm_s,double desired_vz_mm_s);
int livs_r13_phys_pose(void*,int body,double out[7]);
int livs_r13_phys_velocity(void*,int body,double out[6]);
size_t livs_r13_phys_save(void*,char*,size_t);
int livs_r13_phys_load(void*,const char*,size_t);
int livs_r13_phys_contacts(void*,unsigned out[2]);
#ifdef __cplusplus
}
#endif
#ifdef __cplusplus
extern "C" {
#endif
/* Three actual rigid bodies. Contact counts proxy-A, proxy-B, A-B (added,persisted).
 * Calendar grants and action receipts are not physics functions. */
void* livs_r18_phys_create_case(int mode,double px,double pz,double ax,double az,double bx,double bz);
void livs_r18_phys_destroy(void*);
int livs_r18_phys_step(void*,double vx,double vz);
int livs_r18_phys_pose(void*,int body,double out[7]);
int livs_r18_phys_velocity(void*,int body,double out[6]);
int livs_r18_phys_contacts(void*,unsigned out[6]);
size_t livs_r18_phys_save(void*,char*,size_t);
int livs_r18_phys_load(void*,const char*,size_t);
#ifdef __cplusplus
}
#endif

#ifdef __cplusplus
extern "C" {
#endif
/* Four actual rigid bodies. Pairs 01,02,03,12,13,23, each added,persisted per tick.
 * Calendar grants and action receipts are not physics functions. */
void* livs_r19_phys_create_case(int mode,double px,double pz,double rx,double rz,double ax,double az,double bx,double bz);
void livs_r19_phys_destroy(void*);
int livs_r19_phys_step(void*,double vx,double vz,double rvx,double rvz);
int livs_r19_phys_pose(void*,int body,double out[7]);
int livs_r19_phys_velocity(void*,int body,double out[6]);
int livs_r19_phys_drive(void*,double out[2]); /* applied horizontal force magnitude avg two substeps, N */
int livs_r19_phys_contacts(void*,unsigned out[12]);
size_t livs_r19_phys_save(void*,char*,size_t);
int livs_r19_phys_load(void*,const char*,size_t);
#ifdef __cplusplus
}
#endif
