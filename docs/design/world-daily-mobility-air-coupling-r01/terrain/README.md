# WORLD123 six synthetic metric pilot networks

This is a design comparison, not a fine-resolution measured DEM, actual road/alignment, built district, or capacity certificate. Native terrain K5 and Hstrict are the exact W121 replay arrays; no source geometry, population, hubs, or IDs changed. Local coordinates are metric spherical exponential-map east/north offsets from exact native cell center. Heights use same-owner/catchment land-only normalized bilinear interpolation. A node or path sample outside nearest native land, owner or catchment is not connected.

The district consists of a fixed 100 m grid within ±600 m; four R1–R4 residential probes and WORK/SCHOOL/SHOP/CLINIC/TRANSIT probes are planned locations, not historical facts. Edge lengths are piecewise 3D surface length from five samples; grades use horizontal spherical segment length. 12% walk and 6% road/bus are design screens, not actual mode accessibility, speed or capacity. K5 and Hstrict permissions are independent.

N21-U05 alone has frozen W121 candidate ALT. Only W122 native Hstrict 12% path exists, subdivided into ≤100m spherical segments; K5 remains disconnected and whole road chain is not permitted. Other pilots have no ALT point/connection. Demand, facilities/capacity and additional transport engineering are separate experiments.

Reproduce from sibling recovered W121 terrain, population, territory and catchment, W121 site ledger and W122 transport route ledger:
`python build-pilot-network.py`; `python audit-pilot-network.py`. The exact network JSON was rerun independently in a sibling folder and compared byte-for-byte; see replay-sha.txt. Audit checks route nodes, grades, finite lengths, and actual shortest path existence; no fabricated results for unreachable routes.
