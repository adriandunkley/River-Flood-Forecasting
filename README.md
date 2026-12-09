# River flood forecasting in Jamaica

**Adrian Dunkley**  
Climate Studies Group Mona, Department of Physics, The University of the West Indies, Mona, Jamaica  
[adrian.dunkley@mymona.uwi.edu](mailto:adrian.dunkley@mymona.uwi.edu)

The paper tests daily discharge baselines at Alligator Church on the Rio Grande, compares how two CHIRPS products allocate Hurricane Melissa rainfall across days, and checks geographic candidates for matching WRA gauges to Google model outlets. It also proposes a separate evaluation of daily and subdaily flood forecasts.

- [Paper and LaTeX source](paper/)
- [Analysis code, inputs, and provenance](analysis/README.md)
- [Data sources and reuse terms](DATA_SOURCES.md)

## Reproduce the analysis

Obtain the four separately sourced inputs listed in [DATA_SOURCES.md](DATA_SOURCES.md). After acquisition, the validation runs offline. Run from the repository root.

```sh
python analysis/reproduce.py
```

Use Python 3.10 or later with NumPy, pandas, SciPy, Matplotlib, and GDAL Python bindings. Install GDAL and its Python bindings through the same package manager so they use the same native library. A single Conda environment is one way to install the packages.

```sh
conda create -n jamaica-flood -c conda-forge python=3.13 numpy pandas scipy matplotlib gdal
conda activate jamaica-flood
python analysis/reproduce.py
```

The validation command copies the analysis to a temporary directory, removes its reference outputs, reruns the calculations, and compares the regenerated tables and diagnostics. It reports exact matches, differences within numeric tolerance, and any failures. In an environment with separate Python installations for GDAL and pandas, pass `--gis-python` and `--flow-python` with the corresponding executable paths.

The [analysis guide](analysis/README.md) gives commands for individual analyses and for refreshing provider inputs. The empirical results use historical observations and retrospective rainfall. The lead times refer to baseline forecast tests, and the outlet matches are geographic candidates.
