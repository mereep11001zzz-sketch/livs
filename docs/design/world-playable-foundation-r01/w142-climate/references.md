# Physical reference boundary

The R142 constants (Lf=334,000 J/kg, Ci=2,100 J/kg/K, rhoi=917 kg/m³, Ki=2.2 W/m/K) were frozen before the runs. The following primary research and institutional references were checked afterwards for order-of-magnitude consistency, not fit to outcomes.

- NOAA repository, Minchew et al., *Ice rheology in shear margins*, Table 1: pure/glacier ice density 917 kg/m³, Lf 3.34e5 J/kg, heat capacity 2050 J/kg/K and conductivity 2.1 W/m/K. https://repository.library.noaa.gov/view/noaa/27869/noaa_27869_DS1.pdf#page=3
- NOAA RAP RUC land-surface model, section on sea ice: temperature-dependent heat capacity, pure ice density 917.6 kg/m³ at 0°C and conductivity 2.260872 W/m/K; actual vertical heat diffusion PDE. https://rapidrefresh.noaa.gov/internal/pdfs/RUCLSMpaper_30nov15.pdf#page=7
- NASA energy budget table: 2106 J/kg/K ice heat capacity and 0.334e6 J/kg fusion heat. https://ntrs.nasa.gov/api/citations/20240014843/downloads/NEWS%20Integrated%20Analysis.pdf#page=22
- NOAA GFDL, Mellor & Kantha, *An Ice–Ocean Coupled Model*, Table 1: representative sea-ice/snow, seawater and salinity-dependent parameters; far richer than W142. https://www.gfdl.noaa.gov/bibliography/related_files/glm8901.pdf#page=4
- NSIDC, *Science of Sea Ice*: sea salt lowers freezing point (example approximately −1.8°C); actual sea ice thermal structure, currents, melt, saline brine. https://nsidc.org/learn/parts-cryosphere/sea-ice/science-sea-ice
- NSIDC, *Why Sea Ice Matters*: ice-albedo effect and vertical insulation. https://nsidc.org/learn/parts-cryosphere/sea-ice/why-sea-ice-matters

W142 is a freshwater homogeneous finite-slab numerical candidate, including nominal ocean cells, not a sea-ice climate model. The optical thickness 50 kg/m², albedo .55 and heuristic adjacent-surface resistance are declared illustrative settings, not measured values, and not the vertical diffusion equation in NOAA. Real ocean salinity, freezing point, thickness-dependent vertical conduction, snow, brine, currents, geometry, and forcing calibration still require work.
