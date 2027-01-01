#!/bin/bash
set -eux
mkdir -p wrf-build
cd wrf-build
compiler=../../livs-physical-climate-r09/compiler/usr
# absolute path avoids GCC backend lookup relative to temporary working directories
compiler=$(realpath "$compiler")
# stand-alone bridge uses REAL8 and DOUBLE8 consistent
"$compiler/bin/gfortran-14" -B"$compiler/lib/gcc/x86_64-linux-gnu/14/" -B/usr/lib/gcc/x86_64-linux-gnu/14/ -ffree-form -ffree-line-length-none -O2 -fdefault-real-8 -fdefault-double-8 -c ../wrf_bridge.f90 ../reference/module_mp_radar.F ../reference/wsm6_452.F
"$compiler/bin/gfortran-14" -B"$compiler/lib/gcc/x86_64-linux-gnu/14/" -B/usr/lib/gcc/x86_64-linux-gnu/14/ -ffree-form -ffree-line-length-none -O2 -fdefault-real-8 -fdefault-double-8 ../wrf_driver.f90 *.o -o wsm6
