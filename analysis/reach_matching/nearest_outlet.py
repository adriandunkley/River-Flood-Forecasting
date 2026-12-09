"""Find geographic candidates for WRA sites in a fixed GRRR release."""

import csv
from math import asin, cos, radians, sin, sqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
EARTH_RADIUS_KM = 6371.0088


def load_csv(filename):
    with (HERE / filename).open(newline='') as handle:
        return list(csv.DictReader(handle))


def distance_km(first, second):
    lat1, lat2 = (radians(float(point['latitude'])) for point in (first, second))
    lon1, lon2 = (radians(float(point['longitude'])) for point in (first, second))
    hav = sin((lat2 - lat1) / 2)**2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2)**2
    return 2 * EARTH_RADIUS_KM * asin(sqrt(hav))


def main():
    outlets = [row for row in load_csv('grrr_candidate_outlets.csv') if row['return_periods'] == 'True']
    stations = load_csv('wra_stations.csv')
    with (HERE / 'nearest_outlet_results.csv').open('w', newline='') as handle:
        output = csv.writer(handle)
        output.writerow(['wra_id', 'wra_station', 'wra_drainage_km2', 'grrr_gauge_id', 'distance_km'])
        for station in stations:
            outlet = min(outlets, key=lambda point: distance_km(station, point))
            output.writerow([station['wra_id'], station['station'], station['drainage_km2'],
                             outlet['gauge_id'], f'{distance_km(station, outlet):.3f}'])


if __name__ == '__main__':
    main()
