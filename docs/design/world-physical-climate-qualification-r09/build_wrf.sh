#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p compiler wrf-build
for p in gfortran-14.deb libgfortran-14-dev.deb gfortran-14-x86.deb; do dpkg-deb -x "$p" compiler; done
cd wrf-build
for precision in single double; do
 flags=()
 if [[ "$precision" == "double" ]]; then flags=(-fdefault-real-8 -fdefault-double-8); fi
 ../compiler/usr/bin/gfortran-14 -B../compiler/usr/lib/gcc/x86_64-linux-gnu/14/ -B/usr/lib/gcc/x86_64-linux-gnu/14/ -ffree-form -ffree-line-length-none -O2 "${flags[@]}" ../reference/module_mp_kessler.F ../wrf_driver.f90 -o "wrf-kessler-$precision"
done
sha256sum wrf-kessler-single wrf-kessler-double
