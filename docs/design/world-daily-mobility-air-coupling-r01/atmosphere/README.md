# WORLD123 dry two-slab spherical energy and gravity exchange
**Reduced physical comparison, not adopted climate solver.** W121 prognostic dry ideal-gas total-energy horizontal dynamics are extended to two fixed geometric slabs with midpoint heights z=500,1500m and 1km thickness each, inspired by W122 requirement for true gravitational potential energy. This is a distinct model, not equivalence to W122 reduced-gravity shallow water. Same thin spherical shell R=1250km for both layers (z/R small); same angular lever, no resolved vertical angular momentum or varying-radius geometry.

State per slab: column mass M, passive vapor fraction q, tangent momentum, absolute axial A, total E=M cv T+½M|v|²+g z M. The internal-energy difference after subtracting kinetic and gravitational energy determines dry T and integrated pressure P=RD M T; P/DZ is a **representative slab-average pressure in Pa**, approximated as midpoint for interface extrapolation. Actual horizontal EOS/energy flux from W121, with g z times each horizontal mass flux added to total-energy flux. Gravity is fixed 9.80665 m/s². Horizontal gradients produce actual motion; dry vapor passive, no latent/radiative energy.

Vertical exchange closes two parameterized mechanisms:
1. approximate hydrostatic center-to-interface extrapolation p_lower exp(−g Δz/(2RT_lower)), p_upper exp(+g Δz/(2RT_upper)). Signed upward mass transfer = harmonic layer mass μ × [1−exp(−dt/τp)] × tanh(log(pface_lower/pface_upper)), τp=1800s synthetic. It relaxes interface pressure differences; it is not integration of vertical momentum.
2. superadiabatic dry static energy excess cp(T_lower−T_upper)−g Δz drives bidirectional equal-mass convective exchange. Transfer per direction 0.5μ × [1−exp(−dt/τmix)] × min(1,max(0,excess/(cp×20K))), τmix=900s synthetic. Dry adiabatic lapse threshold ≈9.77K/km, not actual environmental moist convection or buoyancy acceleration.

Both transfers carry donor mass, water, meridional and absolute axial momentum, and specific E+P/M (dry enthalpy+KE+gz), representing donor flow work; one signed pair, exactly opposite to adjacent slab. Potential energy changes as mass moves between geometrical heights. No extra heat is added: internal energy follows from total E minus PE and KE. Positivity checks both vertical stages and horizontal RK2 and donor CFL. Horizontal/vertical splitting is symmetric around transport, but the successive pressure and instability relaxation within each vertical update are only first order; observed time-refinement is roughly first order, not RK2 globally.

## Actual 23/23 numerical component gates
320 cells, 2h:
- Hydrostatic matched, isothermal stable column has exactly zero horizontal flow or vertical transfer.
- Initially matched but superadiabatic: dry excess15.232420→4.020356K; 1.33678e16kg exchanged in each convective direction, net downward3.36932e14kg pressure transport. Gravitational PE change −3.30417e18J, corresponding internal increase +3.30417e18J, total energy conserved; not fully neutral after finite 2h.
- Byte-identical initial state with vertical exchange disabled preserves15.232420K excess and remains static. No-G matched physical M,T,v,Q but total energy re-encoded excluding gzM (not byte-identical), gives different dry lapse threshold/pressure imbalance, zero gravitational PE change, convective transfer1.22440e16kg. Gravity is not artificially removed in accepted candidate.
- Spatial thermal/shear/tracer coupled run: max speed10.636m/s; actual pressure flow both directions, superadiabatic RMS8.60753→2.06941K. PE−1.04641e18J, KE−2.62763e17J, internal+1.30918e18J; M/Q/A/E conservation.
- All states positive, global primary ledger ≤1.95e−15; per-layer closure ≤3.45e−15. Independent source/NPZ hash re-read, global M/Q/dry/A/E closure ≤2.04e−15; energy component decomposition residual ≤3.05e−15. Isolated pressure imbalance control 14,699→9,092Pa in 600s, upward transfer only, no convection.
- Independent time refinement decreases mass, T, velocity RMS errors; charts use the same color scale for initial/final stability excess.

Limitations: fixed thickness/density pressure approximations, no prognostic vertical velocity, no continuous hydrostatic or nonhydrostatic primitive equations, no layer displacement or mechanical interface storage, no dry-static energy/pressure relaxation calibration, no hydrostatic balanced horizontal rotation test beyond inherited W121. Baroclinic pressure interfaces, terrain, moist EOS, condensation, latent heat, radiation and real-world climate calibration remain absent. Energy conservation of the implemented exchange is not proof of physical entropy stability or atmospheric realism. Do not use as global climate field or country environmental adoption.

Reproduce:
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python run.py
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python audit.py
  MPLCONFIGDIR=/tmp/livs-mpl python draw.py

README, sphere.py/axial.py/energy.py (carried W121), atmosphere.py, run.py, audit.py, draw.py, atmos-arrays.npz, atmos-review.json, independent-audit.json, atmos-review.png. No edits to W121/W122.
