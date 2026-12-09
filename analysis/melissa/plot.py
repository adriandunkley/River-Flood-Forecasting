"""Plot the spatial and timing results of the Melissa forcing analysis."""
import csv
import json
from math import cos, radians
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize
from matplotlib.lines import Line2D
from matplotlib.path import Path as PlotPath
from matplotlib.patches import PathPatch
import numpy as np

ROOT = Path(__file__).parent
INK = '#132C42'
MUTED = '#47596A'
GRID = '#DFE7EE'
SAT = '#007275'
RNL = '#9F481E'

plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'text.color': INK, 'axes.labelcolor': INK,
    'axes.edgecolor': GRID, 'xtick.color': MUTED, 'ytick.color': MUTED,
    'axes.titlesize': 10, 'axes.titleweight': 'bold', 'legend.fontsize': 8,
    'xtick.labelsize': 8, 'ytick.labelsize': 8, 'pdf.fonttype': 42,
})


def figures_save(fig, name):
    for suffix in ('png', 'pdf'):
        fig.savefig(ROOT / f'{name}.{suffix}', dpi=300, facecolor='white')
    plt.close(fig)


def shape_path(geometry):
    polygons = geometry['coordinates']
    if geometry['type'] == 'Polygon':
        polygons = [polygons]
    vertices, codes = [], []
    for polygon in polygons:
        for ring in polygon:
            vertices.extend(ring)
            codes.extend([PlotPath.MOVETO, *([PlotPath.LINETO] * (len(ring) - 2)), PlotPath.CLOSEPOLY])
    return PlotPath(vertices, codes)


def draw_map(rows, features):
    fig = plt.figure(figsize=(8, 4.05), layout=None)
    ax = fig.add_axes((0.05, 0.25, 0.90, 0.60))
    color_ax = fig.add_axes((0.29, 0.14, 0.42, 0.031))
    cmap = plt.get_cmap('YlGnBu')
    scale = Normalize(75, 575)
    for feature in features:
        name = feature['properties']['Wmu_Name']
        color = cmap(scale(float(rows[name]['sat_25_29_oct_mm'])))
        patch = PathPatch(shape_path(feature['geometry']), facecolor=color,
                          edgecolor='#43616A', linewidth=0.45, antialiased=True)
        ax.add_patch(patch)

    locations = {
        'Cabarita River': ((-78.124, 18.297), (-78.24, 18.57)),
        'Black River': ((-77.741, 18.07), (-77.75, 17.77)),
        'Rio Cobre': ((-77.002, 18.049), (-77.11, 18.48)),
        'Hope River': ((-76.758, 18.001), (-76.85, 17.77)),
        'Rio Grande': ((-76.484, 18.102), (-76.47, 18.37)),
        'Plantain Garden River': ((-76.343, 17.964), (-76.27, 17.75)),
    }
    for name, (point, label) in locations.items():
        ax.scatter(*point, s=14, edgecolor=INK, facecolor='white', linewidth=0.75, zorder=3)
        ax.annotate(name, point, label, ha='center', va='center', fontsize=7.6,
                    zorder=4, arrowprops={'arrowstyle': '-', 'color': '#294957',
                                           'linewidth': 0.71, 'shrinkA': 4, 'shrinkB': 3})

    lon_scale = 25 / (111.32 * cos(radians(18)))
    west, lat = -78.35, 17.79
    ax.plot([west, west + lon_scale], [lat, lat], color=INK, linewidth=1.4, zorder=6)
    for lon in (west, west + lon_scale):
        ax.plot([lon, lon], [lat - 0.009, lat + 0.009], color=INK, linewidth=1.0)
    ax.text(west + lon_scale / 2, lat - 0.024, '25 km', ha='center', va='top', fontsize=7)
    ax.annotate('N', (-76.18, 18.50), (-76.18, 18.46), ha='center', va='top', fontsize=7.5,
                arrowprops={'arrowstyle': '-|>', 'color': INK, 'linewidth': 1.1})
    ax.set_xlim(-78.48, -76.07)
    ax.set_ylim(17.68, 18.63)
    ax.set_aspect(1 / cos(radians(18)))
    ax.set_axis_off()
    bar = fig.colorbar(ScalarMappable(norm=scale, cmap=cmap), cax=color_ax,
                       orientation='horizontal', ticks=(100, 200, 300, 400, 500))
    bar.outline.set_visible(False)
    bar.ax.tick_params(length=2.5, width=0.7)
    bar.set_label('Area-weighted rainfall (mm)', size=8, labelpad=4)
    fig.text(0.05, 0.94, 'Rainfall across Jamaica’s watershed management units', fontsize=14,
             fontweight='bold', ha='left')
    fig.text(0.05, 0.882, 'Hurricane Melissa  ·  25–29 October 2025', fontsize=9, color=MUTED)
    fig.text(0.05, 0.025, 'Final CHIRPS v3 SAT rainfall. Boundaries from the Water Resources Authority, Jamaica.',
             fontsize=7.4, color=MUTED)
    figures_save(fig, 'melissa_wmu_map')


def draw_timing(rows):
    fig, panels = plt.subplots(2, 3, figsize=(8, 5.0), sharex=True, sharey=True)
    fig.subplots_adjust(left=0.10, right=0.975, top=0.80, bottom=0.16, hspace=0.42, wspace=0.16)
    days = np.arange(25, 30)
    for name, ax in zip(('Cabarita River', 'Black River', 'Rio Cobre', 'Hope River', 'Rio Grande',
                         'Plantain Garden River'), panels.flat):
        ax.axvspan(27.83, 28.17, color='#E9EFF3', linewidth=0)
        ax.grid(axis='y', color=GRID, linewidth=0.65, zorder=0)
        ax.set_axisbelow(True)
        ax.set_title(name, loc='left', fontsize=9, pad=5)
        for variant, color, linestyle, marker in (('sat', SAT, '-', 'o'), ('rnl', RNL, '--', 's')):
            values = [float(rows[name][f'{variant}_2025_10_{day}_mm']) for day in days]
            ax.plot(days, values, color=color, linestyle=linestyle, marker=marker,
                    linewidth=1.55, markersize=3.5, markeredgewidth=0, zorder=3)
        ax.set_xlim(24.8, 29.2)
        ax.set_ylim(0, 217)
        ax.set_xticks(days)
        ax.set_yticks((0, 50, 100, 150, 200))
        ax.tick_params(axis='both', length=2, color=GRID)
        for side in ('top', 'right', 'left'):
            ax.spines[side].set_visible(False)
    handles = [Line2D([0], [0], color=SAT, marker='o', lw=1.6, label='SAT · IMERG Late timing'),
               Line2D([0], [0], color=RNL, marker='s', linestyle='--', lw=1.6, label='RNL · ERA5 timing')]
    fig.legend(handles=handles, loc='upper left', bbox_to_anchor=(0.044, 0.907), ncol=2,
               handlelength=2.0, columnspacing=2.0, frameon=False, borderaxespad=0)
    fig.text(0.05, 0.94, 'Daily rainfall estimates during Hurricane Melissa', fontsize=14, fontweight='bold')
    fig.text(0.031, 0.475, 'Area-weighted rainfall (mm)', fontsize=9, rotation=90,
             va='center', ha='center')
    fig.text(0.54, 0.085, 'October 2025', fontsize=8.7, ha='center')
    fig.text(0.05, 0.022, 'Both final CHIRPS v3 variants partition the same pentad rainfall totals. Shading marks 28 October.',
             fontsize=7.4, color=MUTED)
    figures_save(fig, 'melissa_wmu_timing')


def main():
    with (ROOT / 'wmu_rainfall.csv').open() as file:
        rows = {row['watershed_management_unit']: row for row in csv.DictReader(file)}
    features = json.loads((ROOT / 'raw' / 'wmu.geojson').read_text())['features']
    draw_map(rows, features)
    draw_timing(rows)


if __name__ == '__main__':
    main()
