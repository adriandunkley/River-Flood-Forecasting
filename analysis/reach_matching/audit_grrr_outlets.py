"""Geographical screening of WRA gauges against the November 2026 GRRR release.

Requires Python, NumPy, PyArrow, and the system libblosc shared library.
The GeoJSON and three GRRR data components are public files. The cache is
reusable and all output distances are spherical great-circle distances.
"""

import argparse
import csv
import ctypes
import ctypes.util
import hashlib
import io
import json
import math
import struct
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import pyarrow.parquet as parquet


RELEASE = ('https://storage.googleapis.com/flood-forecasting/'
           'hydrologic_predictions/distributed_model_2026_11/')
OUTLETS = RELEASE + 'subhybas_outlet_locations_UNOFFICIAL.zarr/'
WRA = ('https://services6.arcgis.com/3R3y1KXaPJ9BFnsU/ArcGIS/rest/services/'
       'Ground_and_Surface_Water_Monitoring_Network__Jamaica_WFL1/FeatureServer/'
       '1/query?where=1%3D1&outFields=*&f=geojson')
SITES = ('Rio Grande at Alligator Church', 'Rio Grande at Fellowship',
         'Rio Cobre at Bog Walk (new)', 'Black River at Lacovia',
         'Hope River nr Gordon Town', 'Cabarita River at Frome')
BOUNDS = (17.6, 18.7, -78.5, -75.9)
EARTH_RADIUS_KM = 6371.0088


def fetch(url, cache):
    path = cache / hashlib.sha256(url.encode()).hexdigest()
    if not path.exists():
        with urlopen(url, timeout=40) as response:
            path.write_bytes(response.read())
    return path.read_bytes()


def decompress(contents):
    library = ctypes.CDLL(ctypes.util.find_library('blosc'))
    library.blosc_decompress.argtypes = ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t
    library.blosc_decompress.restype = ctypes.c_int
    size, = struct.unpack_from('<I', contents, 4)
    decoded = ctypes.create_string_buffer(size)
    if library.blosc_decompress(contents, decoded, size) != size:
        raise ValueError('Cannot decode the Blosc chunk')
    return decoded.raw


def decode_labels(value):
    count, = struct.unpack_from('<I', value, 0)
    labels = []
    position = 4
    for _ in range(count):
        length, = struct.unpack_from('<I', value, position)
        position += 4
        labels.append(value[position:position + length].decode())
        position += length
    return labels


def outlet_candidates(cache):
    metadata = json.loads(fetch(OUTLETS + '.zmetadata', cache))['metadata']
    south, north, west, east = BOUNDS
    arrays = []
    with ThreadPoolExecutor(max_workers=8) as workers:
        for field in ('latitude', 'longitude'):
            layout = metadata[field + '/.zarray']
            size, = layout['shape']
            width, = layout['chunks']
            urls = [f'{OUTLETS}{field}/{i}' for i in range(math.ceil(size / width))]
            blocks = workers.map(lambda url: decompress(fetch(url, cache)), urls)
            arrays.append(np.concatenate([np.frombuffer(block, dtype=layout['dtype'])
                                          for block in blocks])[:size])
        latitudes, longitudes = arrays
        indices = np.flatnonzero((south <= latitudes) & (latitudes <= north)
                                 & (west <= longitudes) & (longitudes <= east))
        width, = metadata['gauge_id/.zarray']['chunks']
        chunks = sorted(set(indices // width))
        urls = [f'{OUTLETS}gauge_id/{i}' for i in chunks]
        blocks = workers.map(lambda url: decode_labels(decompress(fetch(url, cache))), urls)
        ids = dict(zip(chunks, blocks))
    thresholds = parquet.read_table(io.BytesIO(fetch(RELEASE + 'return_periods.parquet', cache)),
                                    columns=['gauge_id'])
    available_thresholds = set(thresholds['gauge_id'].to_pylist())
    rows = []
    for index in indices:
        gauge_id = ids[index // width][index % width]
        rows.append((gauge_id, latitudes[index], longitudes[index],
                     gauge_id in available_thresholds))
    return rows


def distance_km(lat_a, lon_a, lat_b, lon_b):
    lat_a, lon_a, lat_b, lon_b = map(math.radians, (lat_a, lon_a, lat_b, lon_b))
    term = math.sin((lat_b - lat_a) / 2) ** 2
    term += math.cos(lat_a) * math.cos(lat_b) * math.sin((lon_b - lon_a) / 2) ** 2
    return EARTH_RADIUS_KM * 2 * math.asin(math.sqrt(term))


def load_stations(cache):
    metadata = json.loads(fetch(WRA, cache))['features']
    return {feature['properties']['Station']: feature for feature in metadata}


def nearest_candidates(candidates, stations):
    for name in SITES:
        station = stations[name]
        lon, lat = station['geometry']['coordinates']
        area = station['properties']['DrAreaSqKm']
        ranked = sorted((distance_km(lat, lon, *row[1:3]), *row) for row in candidates)
        for rank, (distance, gauge_id, outlet_lat, outlet_lon, threshold) in enumerate(ranked[:2], 1):
            yield (name, lat, lon, area, rank, gauge_id, outlet_lat, outlet_lon,
                   round(distance, 6), threshold)


def save(path, header, rows):
    with path.open('w', newline='') as output:
        writer = csv.writer(output)
        writer.writerow(header)
        writer.writerows(rows)


def restore_inputs(candidates, stations):
    output = Path(__file__).resolve().parent
    write_paths = (output / 'grrr_candidate_outlets.csv', output / 'wra_stations.csv')
    for path in write_paths:
        if path.exists():
            raise FileExistsError(f'Move the existing input before restoring it: {path}')
    save(write_paths[0], ('gauge_id', 'latitude', 'longitude', 'return_periods'), candidates)
    rows = []
    for name in SITES:
        properties = stations[name]['properties']
        rows.append((name, properties['Hydata'].strip(), properties['NewStnCode'].strip(),
                     properties['DrAreaSqKm'], properties['Y'], properties['X']))
    save(write_paths[1], ('station', 'wra_id', 'station_code', 'drainage_km2', 'latitude', 'longitude'), rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=Path('.grrr-cache'))
    parser.add_argument('--output', type=Path, default=Path('.'))
    parser.add_argument('--restore-inputs', action='store_true',
                        help='Create local input CSVs for nearest_outlet.py')
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    args.output.mkdir(parents=True, exist_ok=True)
    candidates = outlet_candidates(args.cache)
    stations = load_stations(args.cache)
    if args.restore_inputs:
        restore_inputs(candidates, stations)
    save(args.output / 'grrr_jamaica_bounding_box.csv',
         ('gauge_id', 'latitude', 'longitude', 'return_period_row'), candidates)
    save(args.output / 'grrr_nearest_candidates.csv',
         ('wra_station', 'wra_latitude', 'wra_longitude', 'wra_area_km2', 'distance_rank',
          'gauge_id', 'outlet_latitude', 'outlet_longitude', 'distance_km', 'return_period_row'),
         nearest_candidates(candidates, stations))


if __name__ == '__main__':
    main()
