# Hurricane Melissa rainfall across Jamaica’s watersheds

This package reproduces the rainfall analysis for 26 Watershed Management Units (WMUs) using final CHIRPS v3 rainfall and Water Resources Authority (WRA) boundaries. It quantifies rainfall forcing and sensitivity to daily temporal disaggregation. CHIRPS supplies retrospectively estimated rainfall. The package contains no river discharge simulation or issued forecast.

## Reproduce with source inputs

Install Python 3 with GDAL bindings, NumPy, SciPy and Matplotlib. The analysis ran with Python 3.13.5, GDAL 3.10.3, NumPy 2.2.4, SciPy 1.15.3 and Matplotlib 3.10.1. The evaluation used `/usr/bin/python3`, whose system packages include GDAL bindings. Run from this directory using a Python with those packages available. Follow the [source guide](../../DATA_SOURCES.md) to obtain the WRA boundary file. The analysis runs offline once the inputs are in `raw/`.

```sh
python analyse.py
python plot.py
```

`raw/` includes 14 GeoTIFF subsets, for the two variants on 25–31 October 2025, retrieved 8 December 2026, together with the source manifest. The manifest records the original WRA geometry query and expected hash. CHIRPS raster values are expressed in mm per product date. The producer archives are listed in `raw/source_manifest.json`, along with SHA-256 hashes of original and clipped files. The optional `python acquire.py` repeats source downloads and extraction. Run it in a separate copy because it updates the input snapshots and source manifest. It requires internet access and obtains the versions served at those URLs. It downloads temporary full-size rasters in parallel and crops the source grid without resampling. The clip upper-left corner is longitude −78.50°, latitude 18.60° and the lower-right corner is longitude −76.10°, latitude 17.60°. Compare source or subset hashes before using newly downloaded data.

## Spatial and time windows

Both product variants use the same station-blended pentad rainfall totals. SAT allocates pentad amounts among days using IMERG Late V07. RNL uses ERA5. The daily weights are based on UTC calendar-day information, while original station measurements can use other reporting windows. The 25–29 October window corresponds to the date labels used in the Jamaica event assessment and clips two pentads. The 26–31 October window covers the complete end-of-month pentad and provides a check on shared totals. October 28 marks Melissa’s landfall in Jamaica.

The source grid uses WGS 84 and 0.05° spacing. The calculation intersects WRA WMU boundaries with grid cells in EPSG:6933, a projected equal-area coordinate reference system. The Rio Cobre and Rio Minho source polygons are repaired with GDAL/GEOS MakeValid before intersection. The same land-valid cell mask must be available across all 14 rasters. Nonfinite values, declared NoData values, and `-9999` source fill values are excluded. Each date’s rainfall is weighted by the intersection area and divided by valid covered area. No uncovered portion is treated as dry. The mask covered each WMU to numerical precision. Values of coverage that exceed 100% by floating-point rounding are capped at 100%. Areas express the full WRA WMU, which may differ from the contributing area above a specific stream gauge.

`native_cells_intersected` counts cells with positive overlap area. `effective_cell_count` is the inverse of the sum of squared normalized overlap weights, `(sum a)^2/sum(a^2)`. This statistic characterizes area concentration across native grid cells and does not measure the number of independent samples.

## Outputs

- `wmu_rainfall.csv` gives daily and event-window rainfall estimates, coverage and effective cell counts by unit name and identifier.
- `rainfall_metrics.json` gives spatial rank correlation, agreement and peak-day diagnostics, and selected unit rows.
- `melissa_wmu_map.pdf` and `melissa_wmu_timing.pdf` are vector figures. Corresponding PNGs are 300 dpi.

## Sources and licensing

- Climate Hazards Center, University of California, Santa Barbara. CHIRPS v3 data and dataset documentation. https://doi.org/10.15780/G2JQ0P and https://www.chc.ucsb.edu/data/chirps3. Dataset licence CC BY 4.0, with attribution to the Climate Hazards Center. Daily conventions and known limitations. https://data.chc.ucsb.edu/products/CHIRPS/v3.0/daily/final/readme.txt
- Water Resources Authority, Government of Jamaica. Watershed Management Unit, FeatureServer layer 4. The service is public and its ArcGIS item lists no reuse licence. https://services6.arcgis.com/3R3y1KXaPJ9BFnsU/ArcGIS/rest/services/Ground_and_Surface_Water_Monitoring_Network__Jamaica_WFL1/FeatureServer/4
- ECLAC and partners. *Assessment of the Effects and Impacts of Hurricane Melissa in Jamaica.* Chapter I and Map I.4. https://jamaica.un.org/sites/default/files/2026-06/S2600334_en.pdf
- NOAA National Hurricane Center. *Hurricane Melissa (AL132025), 21–31 October 2025.* https://www.nhc.noaa.gov/data/tcr/AL132025_Melissa.pdf
