"""Frozen-geometry continuous riming candidate for small droplets.
Liquid count exponential depletion with competition between persistent
collectors. Every water droplet contributes one event. Ice number unchanged.
Only candidate for small mass ratio; no validation of 1% cutoff or kernel."""
import math,numpy as np
from numba import njit
@njit
def continuous_events(Nl,Ni,Kl,ml,heat):
 B=len(Nl);events=np.zeros_like(Kl);used=0.;raw=0.
 for i in range(B):
  if Nl[i]<=0:continue
  hazard=0.
  for j in range(B):hazard+=Kl[i,j]*Ni[j]
  if hazard<=0:continue
  e=Nl[i]*(-math.expm1(-hazard));raw+=Nl[i]*hazard
  for j in range(B):events[i,j]=e*(Kl[i,j]*Ni[j]/hazard)
  used+=e*ml[i]
 f=1. if used<=0 else min(1.,heat/used)
 return events*f,raw,events.sum(),used,used*f
