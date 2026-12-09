# Analysis guide

The analyses run independently once their inputs are available. The [source guide](../DATA_SOURCES.md) gives retrieval and transcription instructions. The [validation record](VALIDATION.md) documents results from the archived inputs.

## Rio Grande daily discharge

The source is Kerr, Carman and Cunningham (2002), *Rapid Rural Appraisal of the Rio Grande Watershed*, WRA station 10120103, appendices A-1 and A-2, printed pages 73–76. The [NEPA archive](https://websitearchive2020.nepa.gov.jm/projects/R2RW/R2RW%20CD%20-%2001/016/016.pdf#page=75) reproduces WRA tables of daily flow in cubic feet per second. The file `rio_grande_alligator_church_daily.csv` is the working transcription. Daily values follow the archive's column order and calendar month lengths. The archive marks estimated figures with `e`, encoded as 1 in `source_estimated`. The 1999 indexed table repeats a day-28 label after day 28. Eleven entries are recorded as calendar day 29 and preserve the discrepant label in `source_printed_day`. The indexed 2000 rows omit day numbers. Their dates follow row order. All January and December values and estimate flags in both years were checked against a fresh reading of the archive's indexed text. The archive did not provide page images for a visual comparison.

From this `analysis/` directory, run the following command with NumPy, pandas and Matplotlib installed.

```sh
python rio_grande/benchmark_rio_grande.py
```

Strict preparation fits the 1999 reference and excludes estimated values and ambiguous source dates. The inclusive sensitivity uses all archived values. Outputs include a CSV for each scoring run, a JSON file with the sample and threshold details, and both PNG and PDF charts. Direct comparisons use the same 2000 target dates for all three leads and methods within a run. Gauge persistence assumes the previous completed daily value is available at issue time.

## Hurricane Melissa rainfall

The `melissa` folder includes 14 CHIRPS v3 Jamaica raster clips and a source manifest. Retrieve the WRA boundaries as described in the [source guide](../DATA_SOURCES.md). Follow the dependency and provenance details in [melissa/README.md](melissa/README.md), then run from this `analysis/` directory.

```sh
python melissa/analyse.py
python melissa/plot.py
```

The rainfall CSV gives each unit's daily and event-window totals for the two CHIRPS variants. The JSON file contains the timing and spatial agreement diagnostics. The WRA Watershed Management Units are distinct from individual gauge catchments. CHIRPS v3 is used with attribution to UCSB's Climate Hazards Center. See the [data source notes](../DATA_SOURCES.md) for provider terms.

## Geographic screen of candidate model outlets

The geographic screen used six WRA station locations and 103 candidate Google Runoff Reanalysis & Reforecast (GRRR) outlets. Outlet coordinates come from the [unofficial outlet coordinate array](https://storage.googleapis.com/flood-forecasting/hydrologic_predictions/distributed_model_2026_11/subhybas_outlet_locations_UNOFFICIAL.zarr/.zmetadata) in the November 2026 distributed-model release. Coordinates were filtered to 17.6°–18.7°N and 78.5°–75.9°W and joined on gauge ID to the published [return-period table](https://storage.googleapis.com/flood-forecasting/hydrologic_predictions/distributed_model_2026_11/return_periods.parquet). The six observed station points and drainage areas come from [WRA surface-water station metadata](https://services6.arcgis.com/3R3y1KXaPJ9BFnsU/ArcGIS/rest/services/Ground_and_Surface_Water_Monitoring_Network__Jamaica_WFL1/FeatureServer/1). To recalculate nearest geodesic candidates on a sphere from the locally restored inputs, run the following command. This screen does not determine river connectivity or forecast coverage.

```sh
python reach_matching/nearest_outlet.py
```

To rebuild the candidate screen directly from the source archives, run `python reach_matching/audit_grrr_outlets.py --output reach_matching/source_audit` from this directory with NumPy, PyArrow and the system Blosc library. This optional run downloads the public return-period table and outlet coordinates.
