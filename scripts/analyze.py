"""Vision Zero analysis of Chicago traffic crashes, 2018-2025.

Reads the aggregate tables in data/raw/ (produced by scripts/fetch_aggregates.py
from the City of Chicago open data API), checks that they reconcile with each
other, and writes summary tables to results/ and charts to figures/.

KSI = a crash whose most severe injury was fatal or incapacitating
("killed or seriously injured"), the standard Vision Zero outcome.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

ROOT = Path(__file__).resolve().parents[1]
RAW, FIG, RES = ROOT / "data" / "raw", ROOT / "figures", ROOT / "results"
FIG.mkdir(exist_ok=True)
RES.mkdir(exist_ok=True)

BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN, VIOLET, RED = (
    "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647")
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID,
    "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "axes.titleweight": "bold", "axes.titlesize": 12, "axes.titlecolor": INK,
    "axes.titlelocation": "left", "figure.dpi": 150, "savefig.bbox": "tight",
})
DOW = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]  # Socrata crash_day_of_week: 1 = Sunday


def load() -> dict[str, pd.DataFrame]:
    years = pd.DataFrame(json.loads((RAW / "q01_by_year.json").read_text())).astype(float)
    years = years.rename(columns={"y": "year", "n": "crashes", "inj": "injuries",
                                  "fat": "fatalities", "inc": "incapacitating_injuries"}).astype(int)
    return {
        "years": years,
        "dow_hour": pd.read_csv(RAW / "q02_dow_hour_all.csv", index_col=0),
        "hour_ksi": pd.read_csv(RAW / "q03_hour_ksi.csv"),
        "type": pd.read_csv(RAW / "q04_crash_type.csv"),
        "cause": pd.read_csv(RAW / "q05_primary_cause.csv", sep="|"),
        "light_speed": pd.read_csv(RAW / "q06_lighting_by_speed_limit.csv", sep="|"),
        "streets": pd.read_csv(RAW / "q07_top25_streets_ksi.csv"),
        "grid": pd.read_csv(RAW / "q08_ksi_grid_002deg.csv"),
        "monthly": pd.read_csv(RAW / "q09_monthly.csv"),
    }


def reconcile(t: dict[str, pd.DataFrame]) -> dict:
    """Every table is a different slice of the same records, so totals must agree."""
    crashes = int(t["years"]["crashes"].sum())
    fatal = int(t["years"]["fatalities"].sum())
    ksi = int(t["hour_ksi"]["ksi_crashes"].sum())
    checks = {
        "crashes: by year": crashes,
        "crashes: day x hour": int(t["dow_hour"].to_numpy().sum()),
        "crashes: by crash type": int(t["type"]["crashes"].sum()),
        "crashes: by primary cause": int(t["cause"]["crashes"].sum()),
        "crashes: by month": int(t["monthly"]["crashes"].sum()),
        "KSI: by hour": ksi,
        "KSI: by crash type": int(t["type"]["ksi_crashes"].sum()),
        "KSI: by primary cause": int(t["cause"]["ksi_crashes"].sum()),
        "KSI: by month": int(t["monthly"]["ksi_crashes"].sum()),
        "fatalities: by year": fatal,
        "fatalities: by hour": int(t["hour_ksi"]["fatalities"].sum()),
        "fatalities: by crash type": int(t["type"]["fatalities"].sum()),
        "fatalities: by primary cause": int(t["cause"]["fatalities"].sum()),
    }
    for k, v in checks.items():
        ref = crashes if k.startswith("crashes") else ksi if k.startswith("KSI") else fatal
        assert v == ref, f"{k}: {v} != {ref}"
    assert t["monthly"].groupby("year")["crashes"].sum().tolist() == t["years"]["crashes"].tolist()
    return {"total_crashes": crashes, "ksi_crashes": ksi, "fatalities": fatal,
            "ksi_with_location": int(t["grid"]["ksi_crashes"].sum()), "checks_passed": len(checks) + 1}


def main() -> None:
    t = load()
    summary = reconcile(t)
    yrs = t["years"].copy()
    m = t["monthly"]
    yrs["ksi_crashes"] = m.groupby("year")["ksi_crashes"].sum().to_numpy()
    yrs["ped_bike_ksi_crashes"] = m.groupby("year")["ped_bike_ksi_crashes"].sum().to_numpy()
    yrs["ksi_per_1000_crashes"] = (1000 * yrs["ksi_crashes"] / yrs["crashes"]).round(1)
    yrs.to_csv(RES / "yearly_summary.csv", index=False)

    ct = t["type"].copy()
    ct["ksi_rate_pct"] = (100 * ct["ksi_crashes"] / ct["crashes"]).round(2)
    ct["share_of_crashes_pct"] = (100 * ct["crashes"] / ct["crashes"].sum()).round(1)
    ct["share_of_ksi_pct"] = (100 * ct["ksi_crashes"] / ct["ksi_crashes"].sum()).round(1)
    ct["share_of_fatalities_pct"] = (100 * ct["fatalities"] / ct["fatalities"].sum()).round(1)
    ct.to_csv(RES / "crash_type_severity.csv", index=False)

    cause = t["cause"].copy()
    cause["ksi_rate_pct"] = (100 * cause["ksi_crashes"] / cause["crashes"]).round(2)
    cause.to_csv(RES / "primary_cause_severity.csv", index=False)

    hours = t["hour_ksi"].copy()
    hours["crashes"] = t["dow_hour"].sum(axis=0).to_numpy()
    hours["ksi_rate_pct"] = (100 * hours["ksi_crashes"] / hours["crashes"]).round(2)
    hours["fatalities_per_1000_crashes"] = (1000 * hours["fatalities"] / hours["crashes"]).round(2)
    hours.to_csv(RES / "hour_severity.csv", index=False)

    ls = t["light_speed"]
    speed = ls.groupby("posted_speed_limit")[["crashes", "ksi_crashes", "fatalities"]].sum()
    speed["ksi_rate_pct"] = (100 * speed["ksi_crashes"] / speed["crashes"]).round(2)
    speed.to_csv(RES / "speed_limit_severity.csv")
    light = ls.groupby("lighting_condition")[["crashes", "ksi_crashes", "fatalities"]].sum()
    light["ksi_rate_pct"] = (100 * light["ksi_crashes"] / light["crashes"]).round(2)
    light["fatalities_per_1000_crashes"] = (1000 * light["fatalities"] / light["crashes"]).round(2)
    light.to_csv(RES / "lighting_severity.csv")

    st = t["streets"].copy()
    st["ksi_rate_pct"] = (100 * st["ksi_crashes"] / st["crashes"]).round(2)
    st.to_csv(RES / "top25_streets.csv", index=False)

    g = t["grid"].copy()
    g["lat"] = (g["lat_bin"] + 0.5) / 50
    g["lon"] = (g["lon_bin"] + 0.5) / 50
    g = g.sort_values("ksi_crashes", ascending=False)
    g["cum_share"] = g["ksi_crashes"].cumsum() / g["ksi_crashes"].sum()
    cells_for_half = int((g["cum_share"] < 0.5).sum() + 1)
    g.to_csv(RES / "ksi_grid_cells.csv", index=False)

    ped = ct.set_index("first_crash_type").loc[["PEDESTRIAN", "PEDALCYCLIST"]]
    summary.update({
        "period": "2018-01-01 to 2025-12-31",
        "ksi_per_1000_crashes_overall": round(1000 * summary["ksi_crashes"] / summary["total_crashes"], 1),
        "ped_bike_share_of_crashes_pct": round(100 * ped["crashes"].sum() / summary["total_crashes"], 1),
        "ped_bike_share_of_ksi_pct": round(100 * ped["ksi_crashes"].sum() / summary["ksi_crashes"], 1),
        "ped_bike_share_of_fatalities_pct": round(100 * ped["fatalities"].sum() / summary["fatalities"], 1),
        "pedestrian_ksi_rate_pct": float(ct.set_index("first_crash_type").loc["PEDESTRIAN", "ksi_rate_pct"]),
        "rear_end_ksi_rate_pct": float(ct.set_index("first_crash_type").loc["REAR END", "ksi_rate_pct"]),
        "grid_cells_with_ksi": int(len(g)),
        "grid_cells_holding_half_of_ksi": cells_for_half,
        "grid_cell_share_for_half_pct": round(100 * cells_for_half / len(g), 1),
        "night_fatalities_per_1000_crashes_22_to_04": round(
            1000 * hours.query("hour >= 22 or hour <= 4")["fatalities"].sum()
            / hours.query("hour >= 22 or hour <= 4")["crashes"].sum(), 2),
        "day_fatalities_per_1000_crashes_07_to_18": round(
            1000 * hours.query("7 <= hour <= 18")["fatalities"].sum()
            / hours.query("7 <= hour <= 18")["crashes"].sum(), 2),
        "unable_to_determine_cause_share_pct": round(
            100 * cause.set_index("prim_contributory_cause").loc["UNABLE TO DETERMINE", "crashes"]
            / summary["total_crashes"], 1),
        "fatalities_2021_peak": int(yrs.set_index("year").loc[2021, "fatalities"]),
        "fatalities_2025": int(yrs.set_index("year").loc[2025, "fatalities"]),
        "ksi_2018": int(yrs.set_index("year").loc[2018, "ksi_crashes"]),
        "ksi_2025": int(yrs.set_index("year").loc[2025, "ksi_crashes"]),
    })
    (RES / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))

    # ---------------- figures ----------------
    # 1. yearly crashes vs KSI (two panels, never a dual axis)
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.8))
    for ax, col, title, c in zip(axes, ["crashes", "ksi_crashes", "fatalities"],
                                 ["All reported crashes", "Crashes that killed or seriously injured (KSI)",
                                  "People killed"], [INK2, ORANGE, RED]):
        ax.bar(yrs["year"], yrs[col], color=c, width=0.6)
        for x, v in zip(yrs["year"], yrs[col]):
            ax.text(x, v, f"{v:,}", ha="center", va="bottom", fontsize=7, color=INK)
        ax.set_title(title, fontsize=10)
        ax.set_xticks(yrs["year"], [str(y)[2:] for y in yrs["year"]])
        ax.grid(axis="x", visible=False)
    fig.suptitle("Chicago crashes, 2018-2025: volume rebounded after 2020, severity peaked in 2021",
                 x=0.01, ha="left", fontweight="bold", color=INK)
    fig.tight_layout()
    fig.savefig(FIG / "01_yearly_trends.png")
    plt.close(fig)

    # 2. monthly KSI with 12-month rolling mean
    m = m.assign(date=pd.to_datetime(dict(year=m["year"], month=m["month"], day=1)))
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(m["date"], m["ksi_crashes"], color=ORANGE, alpha=0.35, linewidth=1.5)
    ax.plot(m["date"], m["ksi_crashes"].rolling(12).mean(), color=ORANGE, linewidth=2.5)
    ax.plot(m["date"], m["ped_bike_ksi_crashes"], color=BLUE, alpha=0.35, linewidth=1.5)
    ax.plot(m["date"], m["ped_bike_ksi_crashes"].rolling(12).mean(), color=BLUE, linewidth=2.5)
    ax.annotate("All KSI crashes", (m["date"].iloc[-1], m["ksi_crashes"].rolling(12).mean().iloc[-1]),
                xytext=(6, 0), textcoords="offset points", va="center", color=INK)
    ax.annotate("Pedestrian and cyclist KSI", (m["date"].iloc[-1],
                m["ped_bike_ksi_crashes"].rolling(12).mean().iloc[-1]),
                xytext=(6, 0), textcoords="offset points", va="center", color=INK)
    ax.set_ylabel("KSI crashes per month")
    ax.set_title("Monthly serious crashes (thin) and 12-month average (thick)")
    ax.set_xlim(m["date"].iloc[0], m["date"].iloc[-1] + pd.Timedelta(days=500))
    fig.savefig(FIG / "02_monthly_ksi.png")
    plt.close(fig)

    # 3. day x hour heatmap of all crashes
    blues = LinearSegmentedColormap.from_list("b", ["#f2f7fd", "#9cc3f1", BLUE, "#123f73"])
    dh = t["dow_hour"].to_numpy() / 8  # average per year
    fig, ax = plt.subplots(figsize=(11, 3.6))
    im = ax.imshow(dh, aspect="auto", cmap=blues)
    ax.set_yticks(range(7), DOW)
    ax.set_xticks(range(0, 24, 2), [f"{h:02d}:00" for h in range(0, 24, 2)])
    ax.grid(False)
    cb = fig.colorbar(im, ax=ax, pad=0.01)
    cb.set_label("Crashes per year", color=INK2)
    cb.outline.set_visible(False)
    ax.set_title("When crashes happen: weekday rush hours, and late weekend nights")
    fig.savefig(FIG / "03_day_hour_heatmap.png")
    plt.close(fig)

    # 4. severity by hour: KSI rate and fatality rate (two panels)
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.8))
    axes[0].bar(hours["hour"], hours["ksi_rate_pct"], color=ORANGE, width=0.7)
    axes[0].set_title("Share of crashes that are KSI (%)", fontsize=10)
    axes[1].bar(hours["hour"], hours["fatalities_per_1000_crashes"], color=RED, width=0.7)
    axes[1].set_title("Deaths per 1,000 crashes", fontsize=10)
    for ax in axes:
        ax.set_xticks(range(0, 24, 3), [f"{h:02d}" for h in range(0, 24, 3)])
        ax.set_xlabel("Hour of day")
        ax.grid(axis="x", visible=False)
    fig.suptitle("Night crashes are fewer but far deadlier", x=0.01, ha="left",
                 fontweight="bold", color=INK)
    fig.tight_layout()
    fig.savefig(FIG / "04_severity_by_hour.png")
    plt.close(fig)

    # 5. crash type: share of crashes vs share of KSI vs share of deaths
    top = ct.sort_values("ksi_crashes", ascending=False).head(9).iloc[::-1]
    y = np.arange(len(top))
    fig, ax = plt.subplots(figsize=(9, 5.5))
    h = 0.27
    ax.barh(y + h, top["share_of_crashes_pct"], height=h, color=INK2, label="Share of all crashes")
    ax.barh(y, top["share_of_ksi_pct"], height=h, color=ORANGE, label="Share of KSI crashes")
    ax.barh(y - h, top["share_of_fatalities_pct"], height=h, color=RED, label="Share of deaths")
    ax.set_yticks(y, [s.title() for s in top["first_crash_type"]])
    ax.set_xlabel("% of total, 2018-2025")
    ax.set_title("Pedestrian crashes: 2.5% of crashes, 24% of serious crashes")
    ax.legend(frameon=False, loc="lower right")
    ax.grid(axis="y", visible=False)
    fig.savefig(FIG / "05_crash_type_shares.png")
    plt.close(fig)

    # 6. top causes by KSI (excluding non-informative codes)
    skip = {"UNABLE TO DETERMINE", "NOT APPLICABLE"}
    cs = cause[~cause["prim_contributory_cause"].isin(skip)].head(12).iloc[::-1]
    lab = (cs["prim_contributory_cause"].str.replace(
        "OPERATING VEHICLE IN ERRATIC, RECKLESS, CARELESS, NEGLIGENT OR AGGRESSIVE MANNER",
        "Erratic, reckless or aggressive driving").str.replace(
        " (USE WHEN ARREST IS EFFECTED)", "", regex=False).str.capitalize())
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.barh(lab, cs["ksi_crashes"], color=ORANGE, height=0.6)
    for yi, (v, r) in enumerate(zip(cs["ksi_crashes"], cs["ksi_rate_pct"])):
        ax.text(v + 20, yi, f"{v:,}  ({r:.1f}% of its crashes)", va="center", fontsize=8, color=INK)
    ax.set_xlabel("KSI crashes, 2018-2025 (primary cause as coded by police)")
    ax.set_xlim(0, cs["ksi_crashes"].max() * 1.45)
    ax.set_title("Leading recorded causes of serious crashes")
    ax.grid(axis="y", visible=False)
    fig.savefig(FIG / "06_primary_causes.png")
    plt.close(fig)

    # 7. top corridors
    s10 = st.head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.barh(s10["street_name"].str.title(), s10["ksi_crashes"], color=ORANGE, height=0.6)
    for yi, (v, f) in enumerate(zip(s10["ksi_crashes"], s10["fatalities"])):
        ax.text(v + 5, yi, f"{v}  ({f} deaths)", va="center", fontsize=8, color=INK)
    ax.set_xlim(0, s10["ksi_crashes"].max() * 1.25)
    ax.set_xlabel("KSI crashes, 2018-2025")
    ax.set_title("Corridors with the most serious crashes (whole street, not per mile)")
    ax.grid(axis="y", visible=False)
    fig.savefig(FIG / "07_top_corridors.png")
    plt.close(fig)

    # 8. KSI hotspot grid map (each cell is 0.02 x 0.02 degrees, about 2.2 x 1.7 km)
    reds = LinearSegmentedColormap.from_list("o", ["#fff1e9", "#f9b38f", ORANGE, "#8a3208"])
    lat0, lon0 = g["lat_bin"].min(), g["lon_bin"].min()
    grid = np.full((g["lat_bin"].max() - lat0 + 1, g["lon_bin"].max() - lon0 + 1), np.nan)
    grid[g["lat_bin"] - lat0, g["lon_bin"] - lon0] = g["ksi_crashes"]
    extent = [lon0 / 50, (g["lon_bin"].max() + 1) / 50, lat0 / 50, (g["lat_bin"].max() + 1) / 50]
    fig, ax = plt.subplots(figsize=(6.5, 8))
    im = ax.imshow(grid, origin="lower", extent=extent, cmap=reds, interpolation="nearest")
    for rank, (_, r) in enumerate(g.head(5).iterrows(), 1):
        ax.annotate(str(rank), (r.lon, r.lat), ha="center", va="center", fontsize=8,
                    color="white", fontweight="bold")
    ax.set_aspect(1 / np.cos(np.radians(41.85)))
    ax.set_xticks(np.arange(-87.9, -87.5, 0.1))
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.grid(False)
    cb = fig.colorbar(im, ax=ax, shrink=0.6, pad=0.02)
    cb.set_label("KSI crashes per cell, 2018-2025", color=INK2)
    cb.outline.set_visible(False)
    ax.set_title(f"Serious-crash hotspots (~2 km cells; 1-5 = top cells)\n"
                 f"{cells_for_half} of {len(g)} cells hold half of all KSI crashes", fontsize=11)
    fig.savefig(FIG / "08_ksi_hotspot_grid.png")
    plt.close(fig)

    # 9. speed limit and lighting
    sp = speed.loc[[15, 20, 25, 30, 35, 40, 45]]
    lt = light.drop(index="UNKNOWN").sort_values("fatalities_per_1000_crashes")
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.8))
    axes[0].bar(sp.index.astype(str), sp["ksi_rate_pct"], color=ORANGE, width=0.6)
    for x, (v, n) in enumerate(zip(sp["ksi_rate_pct"], sp["crashes"])):
        axes[0].text(x, v, f"{v:.1f}%\nn={n:,}", ha="center", va="bottom", fontsize=7, color=INK)
    axes[0].set_xlabel("Posted speed limit (mph)")
    axes[0].set_title("Share of crashes that are KSI, by posted limit", fontsize=10)
    axes[0].set_ylim(0, sp["ksi_rate_pct"].max() * 1.35)
    axes[1].barh(lt.index.str.title(), lt["fatalities_per_1000_crashes"], color=RED, height=0.6)
    axes[1].set_title("Deaths per 1,000 crashes, by lighting", fontsize=10)
    for ax in axes:
        ax.grid(axis="x" if ax is axes[0] else "y", visible=False)
    fig.tight_layout()
    fig.savefig(FIG / "09_speed_and_lighting.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
