"""Get source polygons and clip the published rainfall rasters to Jamaica.

Run with a Python carrying GDAL bindings. The original source URLs and raster
hashes are kept in raw/source_manifest.json; the clipped inputs are sufficient
for conservation, aggregation, and figure reproduction.
"""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import tempfile
from urllib.parse import urlencode
from urllib.request import urlopen

from osgeo import gdal

gdal.UseExceptions()
ROOT = Path(__file__).parent / 'raw'
BOUNDING_BOX = (-78.5, 18.6, -76.1, 17.6)
WRA_LAYER = (
    'https://services6.arcgis.com/3R3y1KXaPJ9BFnsU/ArcGIS/rest/services/'
    'Ground_and_Surface_Water_Monitoring_Network__Jamaica_WFL1/FeatureServer/4/query'
)
CHC = 'https://data.chc.ucsb.edu/products/CHIRPS/v3.0/daily/final'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def acquire(item):
    version, day = item
    name = f'chirps-v3.0.{version}.2025.10.{day:02}.tif'
    url = f'{CHC}/{version}/2025/{name}'
    output = ROOT / name
    with tempfile.TemporaryDirectory() as temp_dir:
        original = Path(temp_dir) / name
        with urlopen(url, timeout=40) as response:
            original.write_bytes(response.read())
        raw_hash = digest(original)
        result = gdal.Translate(str(output), str(original), projWin=BOUNDING_BOX,
                                creationOptions=['COMPRESS=DEFLATE'])
        if result is None:
            raise RuntimeError(f'Failed to clip {url}')
        result.FlushCache()
        result = None
    print(name, flush=True)
    return {'url': url, 'filename': name, 'source_sha256': raw_hash,
            'clipped_sha256': digest(output)}


def main():
    ROOT.mkdir(exist_ok=True)
    wra_url = f'{WRA_LAYER}?{urlencode({"where": "1=1", "outFields": "OBJECTID,Wmu_Name,Hydrobasin,Wmu_Label", "outSR": 4326, "f": "geojson"})}'
    wra_path = ROOT / 'wmu.geojson'
    with urlopen(wra_url, timeout=30) as response:
        wra_path.write_bytes(response.read())
    assert len(json.loads(wra_path.read_text())['features']) == 26
    items = [(version, day) for version in ('rnl', 'sat') for day in range(25, 32)]
    with ThreadPoolExecutor(max_workers=6) as pool:
        products = list(pool.map(acquire, items))
    (ROOT / 'source_manifest.json').write_text(json.dumps({
        'boundaries': {'url': wra_url, 'filename': wra_path.name,
                       'source_sha256': digest(wra_path)},
        'rasters': products, 'clip_bbox_lonlat_upper_left_lower_right': BOUNDING_BOX,
    }, indent=2) + '\n')


if __name__ == '__main__':
    main()
