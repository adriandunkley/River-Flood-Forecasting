"""Aggregate final CHIRPS v3 rainfall over WRA watershed management units."""
import csv
import json
from pathlib import Path

import numpy as np
from osgeo import gdal, ogr, osr
from scipy.stats import spearmanr

ROOT = Path(__file__).parent
RAW = ROOT / 'raw'
DAYS = tuple(range(25, 32))
PRODUCTS = ('rnl', 'sat')
STUDY_NAMES = ('Black River', 'Cabarita River', 'Rio Cobre', 'Rio Grande', 'Hope River')

gdal.UseExceptions()
ogr.UseExceptions()


def srs(epsg):
    coordinate_system = osr.SpatialReference()
    coordinate_system.ImportFromEPSG(epsg)
    coordinate_system.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    return coordinate_system


def read_rasters():
    rain = []
    nodata = []
    transform = None
    for variant in PRODUCTS:
        rain_by_day = []
        for day in DAYS:
            file = RAW / f'chirps-v3.0.{variant}.2025.10.{day:02}.tif'
            grid = gdal.Open(str(file))
            if transform is None:
                transform = grid.GetGeoTransform()
                dims = (grid.RasterYSize, grid.RasterXSize)
            assert transform == grid.GetGeoTransform()
            assert dims == (grid.RasterYSize, grid.RasterXSize)
            assert grid.GetSpatialRef().GetAuthorityCode(None) == '4326'
            band = grid.GetRasterBand(1)
            value = band.ReadAsArray().astype(np.float64)
            declared_nodata = band.GetNoDataValue()
            nodata.append(~np.isfinite(value) | (value == -9999) | (value == declared_nodata))
            rain_by_day.append(value)
        rain.append(rain_by_day)
    rain = np.asarray(rain)
    common = ~np.any(nodata, axis=0)
    assert np.all(rain[:, :, common] >= 0)
    return rain, common, transform


def make_cell(left, bottom, right, top):
    ring = ogr.Geometry(ogr.wkbLinearRing)
    for point in ((left, bottom), (right, bottom), (right, top), (left, top), (left, bottom)):
        ring.AddPoint_2D(*point)
    cell = ogr.Geometry(ogr.wkbPolygon)
    cell.AddGeometry(ring)
    return cell


def gather_cells(common, transform, project):
    upper_lon, dlon, _, upper_lat, _, dlat = transform
    assert dlon > 0 > dlat
    cells = []
    for row, col in np.argwhere(common):
        left = upper_lon + col * dlon
        top = upper_lat + row * dlat
        cell = make_cell(left, top + dlat, left + dlon, top)
        cell.Transform(project)
        cells.append((row, col, cell))
    return cells


def aggregate(features, rain, cells, project):
    result = []
    for feature in features:
        polygon = ogr.CreateGeometryFromJson(json.dumps(feature['geometry']))
        if not polygon.IsValid():
            polygon = polygon.MakeValid()
        polygon.Transform(project)
        area = polygon.GetArea()
        weighted_rain = np.zeros((len(PRODUCTS), len(DAYS)))
        valid_area = 0.0
        areas = []
        for row, col, cell in cells:
            if not polygon.Intersects(cell):
                continue
            overlap = polygon.Intersection(cell)
            overlap_area = overlap.GetArea() if overlap.GetDimension() == 2 else 0.0
            if overlap_area > 0:
                weighted_rain += rain[:, :, row, col] * overlap_area
                valid_area += overlap_area
                areas.append(overlap_area)
        assert 0 < valid_area <= area * 1.000001
        row = {
            'unit_id': feature['properties']['OBJECTID'],
            'watershed_management_unit': feature['properties']['Wmu_Name'],
            'hydrologic_basin': feature['properties']['Hydrobasin'],
            'area_km2': area / 1e6,
            'covered_area_km2': valid_area / 1e6,
            'coverage_pct': min(100.0, 100 * valid_area / area),
            'native_cells_intersected': len(areas),
            'effective_cell_count': valid_area ** 2 / np.sum(np.square(areas)),
        }
        means = weighted_rain / valid_area
        for index, variant in enumerate(PRODUCTS):
            row.update({f'{variant}_2025_10_{day}_mm': rain_mm
                        for day, rain_mm in zip(DAYS, means[index])})
            five_days = means[index, :5]
            five_day_total = np.sum(five_days)
            row[f'{variant}_25_29_oct_mm'] = five_day_total
            row[f'{variant}_26_31_oct_mm'] = np.sum(means[index, 1:])
            row[f'{variant}_peak_day_25_29_oct'] = DAYS[int(np.argmax(five_days))]
            row[f'{variant}_28_oct_share_pct'] = 100*means[index, DAYS.index(28)] / five_day_total
        row['sat_minus_rnl_25_29_oct_mm'] = row['sat_25_29_oct_mm'] - row['rnl_25_29_oct_mm']
        row['sat_minus_rnl_26_31_oct_mm'] = row['sat_26_31_oct_mm'] - row['rnl_26_31_oct_mm']
        result.append(row)
    return sorted(result, key=lambda x: x['unit_id'])


def metrics(rows):
    sat_totals = [item['sat_25_29_oct_mm'] for item in rows]
    rnl_totals = [item['rnl_25_29_oct_mm'] for item in rows]
    differences = [item['sat_minus_rnl_25_29_oct_mm'] for item in rows]
    pentad_differences = [item['sat_minus_rnl_26_31_oct_mm'] for item in rows]
    day_28_differences = [abs(item['sat_2025_10_28_mm'] - item['rnl_2025_10_28_mm']) for item in rows]
    low_coverage = [item['watershed_management_unit'] for item in rows if item['coverage_pct'] < 90]
    return {
        'units': len(rows),
        'units_under_90_pct_coverage': low_coverage,
        'coverage_pct_range': [min(item['coverage_pct'] for item in rows),
                               max(item['coverage_pct'] for item in rows)],
        'effective_cell_count_range': [min(item['effective_cell_count'] for item in rows),
                                       max(item['effective_cell_count'] for item in rows)],
        'sat_25_29_range_mm': [min(sat_totals), max(sat_totals)],
        'rnl_25_29_range_mm': [min(rnl_totals), max(rnl_totals)],
        'spearman_25_29_spatial_ranks': spearmanr(sat_totals, rnl_totals).statistic,
        'mean_absolute_sat_rnl_difference_25_29_mm': np.mean(np.abs(differences)),
        'max_absolute_sat_rnl_difference_25_29_mm': max(abs(x) for x in differences),
        'max_absolute_sat_rnl_difference_26_31_mm': max(abs(x) for x in pentad_differences),
        'mean_absolute_sat_rnl_difference_28_oct_mm': np.mean(day_28_differences),
        'max_absolute_sat_rnl_difference_28_oct_mm': max(day_28_differences),
        'unit_with_max_difference_28_oct': rows[int(np.argmax(day_28_differences))]['watershed_management_unit'],
        'peak_days_sat': {str(day): sum(item['sat_peak_day_25_29_oct'] == day for item in rows)
                          for day in DAYS[:5]},
        'peak_days_rnl': {str(day): sum(item['rnl_peak_day_25_29_oct'] == day for item in rows)
                          for day in DAYS[:5]},
        'units_different_peak_days': [item['watershed_management_unit'] for item in rows
                                     if item['sat_peak_day_25_29_oct'] != item['rnl_peak_day_25_29_oct']],
        'top_5_sat': sorted(rows, key=lambda x: -x['sat_25_29_oct_mm'])[:5],
        'top_5_rnl': sorted(rows, key=lambda x: -x['rnl_25_29_oct_mm'])[:5],
        'study_units': [item for item in rows if item['watershed_management_unit'] in STUDY_NAMES],
    }


def main():
    rain, common, transform = read_rasters()
    features = json.loads((RAW / 'wmu.geojson').read_text())['features']
    project = osr.CoordinateTransformation(srs(4326), srs(6933))
    cells = gather_cells(common, transform, project)
    summary = aggregate(features, rain, cells, project)
    assert len(summary) == 26
    with (ROOT / 'wmu_rainfall.csv').open('w', newline='') as file:
        out = csv.DictWriter(file, fieldnames=summary[0].keys())
        out.writeheader()
        out.writerows({name: round(value, 6) if isinstance(value, (int, float)) else value
                      for name, value in row.items()} for row in summary)
    (ROOT / 'rainfall_metrics.json').write_text(json.dumps(metrics(summary), indent=2) + '\n')


if __name__ == '__main__':
    main()
