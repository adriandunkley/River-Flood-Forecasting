#!/usr/bin/env python3
"""Benchmark daily WRA flows at Rio Grande, Alligator Church, 1999–2000."""

import json
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


DATA_DIR = Path(__file__).resolve().parent
SOURCE = DATA_DIR / "rio_grande_alligator_church_daily.csv"
LEADS = (1, 3, 5)
M3_PER_FT3 = 0.028316846592
METHODS = ("Monthly median", "Persistence", "Reverting persistence")


def metrics(observed, forecast, threshold):
    error = forecast - observed
    correlation = np.corrcoef(observed, forecast)[0, 1]
    variability = np.std(forecast) / np.std(observed)
    bias = np.mean(forecast) / np.mean(observed)
    kge = 1 - np.linalg.norm([correlation - 1, variability - 1, bias - 1])
    nse = 1 - np.sum(error**2) / np.sum((observed - np.mean(observed))**2)
    actual_high = observed > threshold
    forecast_high = forecast > threshold
    hits = np.count_nonzero(actual_high & forecast_high)
    misses = np.count_nonzero(actual_high & ~forecast_high)
    false_alarms = np.count_nonzero(~actual_high & forecast_high)
    return {
        "kge": kge,
        "nse": nse,
        "mae_m3_s": np.mean(np.abs(error)),
        "rmse_m3_s": np.sqrt(np.mean(error**2)),
        "n_high": int(actual_high.sum()),
        "hits": hits,
        "misses": misses,
        "false_alarms": false_alarms,
        "pod": hits / (hits + misses),
        "far": false_alarms / (hits + false_alarms) if hits + false_alarms else None,
        "csi": hits / (hits + misses + false_alarms),
    }


def benchmark(flow, valid):
    train = flow[flow.index.year == 1999].where(valid)
    test = flow[flow.index.year == 2000].where(valid)
    monthly = train.groupby(train.index.month).median()
    threshold = train.dropna().quantile(0.95, interpolation="linear")
    train_monthly = pd.Series(monthly.loc[train.index.month].to_numpy(), index=train.index)
    test_monthly = pd.Series(monthly.loc[test.index.month].to_numpy(), index=test.index)
    train_anomaly = train - train_monthly
    shared = test.notna()
    for lead in LEADS:
        shared &= test.shift(lead).notna()
    scored = test.loc[shared]

    results = []
    for lead in LEADS:
        x = train_anomaly.shift(lead)
        pair = x.notna() & train_anomaly.notna()
        weight = (x[pair] @ train_anomaly[pair]) / (x[pair] @ x[pair])
        weight = float(np.clip(weight, 0, 1))
        forecasts = (
            test_monthly.loc[shared],
            test.shift(lead).loc[shared],
            (test_monthly + weight * (test - test_monthly).shift(lead)).clip(lower=0).loc[shared],
        )
        for method, forecast in zip(METHODS, forecasts, strict=True):
            result = metrics(scored.to_numpy(), forecast.to_numpy(), threshold)
            results.append({"lead_d": lead, "method": method, "n": len(scored),
                            "weight": weight if method == METHODS[-1] else None, **result})

    details = {
        "n_train": int(train.notna().sum()),
        "n_test_available": int(test.notna().sum()),
        "n_test_scored": len(scored),
        "threshold_1999_p95_m3_s": threshold,
        "monthly_medians_m3_s": {str(month): value for month, value in monthly.items()},
    }
    return pd.DataFrame.from_records(results), details, shared


def draw_figure(data, scores, details, shared):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.labelsize": 10,
                         "axes.titleweight": "bold", "axes.spines.top": False,
                         "axes.spines.right": False, "savefig.facecolor": "white", "pdf.fonttype": 42})
    fig, axes = plt.subplot_mosaic([["flow", "flow"], ["mae", "kge"]], figsize=(10, 6.7),
                                   height_ratios=(1.25, 1), layout="constrained")
    test = data[data.index.year == 2000]
    ax = axes["flow"]
    ax.plot(test.index, test["flow_m3_s"], color="#90a9b2", lw=0.9, label="All published values")
    ax.scatter(test.index[shared], test.loc[shared, "flow_m3_s"], s=7, lw=0, color="#175868",
               label="Common verification dates", zorder=3)
    ax.axhline(details["threshold_1999_p95_m3_s"], color="#a24834", lw=1, ls="--",
               label="1999 high-flow screen")
    ax.set_title("Daily discharge at Alligator Church in 2000", loc="left")
    ax.set_ylabel("Discharge (m³/s)")
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_xlim(test.index[0], test.index[-1])
    ax.set_ylim(bottom=0)
    ax.legend(loc="upper left", frameon=False, ncol=3, fontsize=8)

    colors = ("#687583", "#175868", "#a24834")
    marks = ("o", "s", "^")
    for panel, field, title, ylabel in [
        ("mae", "mae_m3_s", "Typical absolute error", "MAE (m³/s)"),
        ("kge", "kge", "Agreement with observed discharge", "Kling–Gupta efficiency"),
    ]:
        ax = axes[panel]
        for method, color, marker in zip(METHODS, colors, marks, strict=True):
            series = scores[scores.method == method]
            ax.plot(series.lead_d, series[field], color=color, marker=marker, lw=1.35, ms=5,
                    label=method)
        ax.set_title(title, loc="left")
        ax.set_xlabel("Forecast lead (days)")
        ax.set_ylabel(ylabel)
        ax.set_xticks(LEADS)
        ax.set_xlim(0.7, 5.3)
        ax.grid(axis="y", alpha=0.25)
    axes["mae"].legend(frameon=False, fontsize=8)
    fig.savefig(DATA_DIR / "rio_grande_benchmark.png", dpi=260)
    fig.savefig(DATA_DIR / "rio_grande_benchmark.pdf")
    plt.close(fig)


def main():
    data = pd.read_csv(SOURCE, index_col="date", parse_dates=True)
    dates = pd.date_range("1999-01-01", "2000-12-31", freq="D", name="date")
    if not data.index.equals(dates) or not data.flow_cfs.gt(0).all():
        raise ValueError("The source must contain one positive discharge value per calendar day")
    printed_mismatch = data.source_printed_day.notna() & data.source_printed_day.ne(data.index.day)
    if not all((data.index[printed_mismatch].year == 1999) & (data.index[printed_mismatch].day == 29)):
        raise ValueError("Unexpected source day-number discrepancy")
    data["flow_m3_s"] = data.flow_cfs * M3_PER_FT3
    strict = data.source_estimated.eq(0) & ~printed_mismatch
    scores, details, shared = benchmark(data.flow_m3_s, strict)
    inclusive, inclusive_details, _ = benchmark(data.flow_m3_s, pd.Series(True, index=data.index))
    details["source_unmarked_counts"] = data.source_estimated.eq(0).groupby(data.index.year).sum().to_dict()
    details["source_estimated_counts"] = data.source_estimated.eq(1).groupby(data.index.year).sum().to_dict()
    details["n_calendar_inferred"] = int(printed_mismatch.sum())
    verified_flow = data.loc[shared.index[shared], "flow_m3_s"]
    details["strict_peak_test_m3_s"] = float(verified_flow.max())
    details["strict_peak_test_date"] = verified_flow.idxmax().date().isoformat()
    details["all_published_peak_2000_m3_s"] = float(data.loc["2000", "flow_m3_s"].max())
    details["all_published_peak_2000_date"] = data.loc["2000", "flow_m3_s"].idxmax().date().isoformat()
    scores.to_csv(DATA_DIR / "rio_grande_metrics.csv", index=False, float_format="%.9g")
    inclusive.to_csv(DATA_DIR / "rio_grande_metrics_inclusive.csv", index=False, float_format="%.9g")
    (DATA_DIR / "rio_grande_summary.json").write_text(
        json.dumps({"strict": details, "inclusive": inclusive_details}, indent=2) + "\n", encoding="utf-8")
    draw_figure(data, scores, details, shared)


if __name__ == "__main__":
    main()
