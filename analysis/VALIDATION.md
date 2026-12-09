# Analysis validation

The clean offline run from the archived input snapshots reproduced the six reference CSV and JSON files byte for byte. It also rebuilt three figures in both PDF and PNG. The saved CHIRPS manifest matched the SHA-256 hashes of all 14 daily raster clips and the WRA boundary file.

```sh
python analysis/reproduce.py --gis-python /usr/bin/python3
```

The discharge benchmark ran with Python 3.12.16, NumPy 2.3.5, pandas 2.2.3 and Matplotlib 3.10.8. The rainfall analysis ran with Python 3.13.5, GDAL 3.10.3, NumPy 2.2.4, SciPy 1.15.3 and Matplotlib 3.10.1. The geographic outlet screen used Python's standard library.

| Checked calculation | Reproduced result |
| --- | --- |
| Rio Grande daily flow | 243 common test dates and 12 high-flow days. Persistence detected 8 at one day, 4 at three days and 2 at five days. |
| Melissa rainfall | 26 watershed management units. Mean absolute difference between SAT and RNL was 5.84 mm over 25–29 October and 29.58 mm on 28 October. |
| Geographic outlet screen | The nearest candidate for the Rio Cobre gauge at Bog Walk was 0.431 km away. |

GDAL reported two self-intersections in the original watershed geometries. The analysis repaired them before computing intersections with rainfall cells. The reproduction checks the calculations against the archived input snapshots. The procedures use historical data and geographic distances, so a separate study must assess the performance of live flood forecasts and verify station-to-outlet links along the river network.
