# Data sources and reuse terms

This repository publishes the paper, analysis code, derived results, and attributed CHIRPS raster subsets. Four third-party inputs are obtained separately. Each source retains its provider's terms.

| Source | Data used | Reuse information |
| --- | --- | --- |
| Climate Hazards Center, University of California, Santa Barbara | Fourteen final CHIRPS v3 daily GeoTIFF subsets for Jamaica, clipped without resampling. | The [dataset article's data availability statement](https://www.nature.com/articles/s41597-026-07096-4) identifies CC BY 4.0 and an applicable rights waiver. Cite the [dataset DOI](https://doi.org/10.15780/G2JQ0P). |
| Water Resources Authority, Government of Jamaica | Watershed management unit polygons and station metadata. | The public [watershed service](https://services6.arcgis.com/3R3y1KXaPJ9BFnsU/ArcGIS/rest/services/Ground_and_Surface_Water_Monitoring_Network__Jamaica_WFL1/FeatureServer/4) and [station service](https://services6.arcgis.com/3R3y1KXaPJ9BFnsU/ArcGIS/rest/services/Ground_and_Surface_Water_Monitoring_Network__Jamaica_WFL1/FeatureServer/1) do not state a reuse licence. |
| National Environment and Planning Agency archive and Water Resources Authority | Daily discharge and estimation flags transcribed from the [Rio Grande watershed report](https://websitearchive2020.nepa.gov.jm/projects/R2RW/R2RW%20CD%20-%2001/016/016.pdf#page=75). | A redistribution licence for the source tables was not identified. |
| Google Runoff Reanalysis & Reforecast | Candidate outlets and their presence in the return-period table from the [November 2026 release](https://developers.google.com/flood-forecasting). | Google identifies CC BY 4.0 for API data. The public outlet coordinate object is labelled unofficial and does not specify separate reuse terms. |

## Obtain the four local inputs

Run the commands below from the repository root. The public sources can change. The [validation record](analysis/VALIDATION.md) refers to the input snapshots used for the paper.

### Watershed boundaries

The archived query URL and expected SHA-256 are in `analysis/melissa/raw/source_manifest.json`. The following command uses the saved query and leaves the raster files and manifest intact.

```sh
python - <<'PY'
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

raw = Path('analysis/melissa/raw')
source = json.loads((raw / 'source_manifest.json').read_text())['boundaries']
with urlopen(source['url'], timeout=30) as response:
    content = response.read()
if hashlib.sha256(content).hexdigest() != source['source_sha256']:
    raise SystemExit('The WRA response differs from the archived boundary snapshot.')
(raw / source['filename']).write_bytes(content)
PY
```

### Station and model outlet metadata

Install NumPy, PyArrow and the system Blosc library. Then run the original provider audit with the restore option.

```sh
python analysis/reach_matching/audit_grrr_outlets.py --restore-inputs \
  --output analysis/reach_matching/source_audit
```

This retrieves the WRA station layer, the November 2026 outlet coordinate array and associated return-period identifiers. It writes `analysis/reach_matching/wra_stations.csv` and `analysis/reach_matching/grrr_candidate_outlets.csv`. Both inputs and the download cache are ignored by Git.

### Rio Grande daily discharge

Transcribe the 1999 and 2000 daily flows for WRA station `10120103` from [appendices A-1 and A-2 of the Rio Grande watershed report](https://websitearchive2020.nepa.gov.jm/projects/R2RW/R2RW%20CD%20-%2001/016/016.pdf#page=75). The relevant PDF pages are 75–78, printed pages 73–76. Save the UTF-8 file as `analysis/rio_grande/rio_grande_alligator_church_daily.csv` with this header.

```csv
date,flow_cfs,source_estimated,source_pdf_page,source_printed_day
```

Write one row per calendar date in ascending order with an ISO date, flow in cubic feet per second, a `1` for entries marked `e` and `0` otherwise, the PDF page number, and the printed day. Preserve repeated day-28 labels in the 1999 source on the corresponding calendar day 29. Leave the final field blank where the indexed 2000 table omits a day label. The [analysis guide](analysis/README.md) describes the source checks. The archived transcription has 731 data rows. Its SHA-256 with LF line endings is `4934b3706aaa4b82ee39b548775bd27a15f86e6748f85affb3547fdbe1713116`.

After restoring all four inputs, run `python analysis/reproduce.py`.
