# Chicago Vision Zero: where, when and how serious crashes happen (2018-2025)

A Vision Zero style analysis of every police-reported traffic crash in Chicago from January 2018 through December 2025: **877,922 crashes, 16,017 of them killing or seriously injuring someone, and 1,063 people killed.**
The goal is the one a city traffic-safety team has: find the places, times and crash types that produce death and serious injury, so that engineering and enforcement money goes where it prevents the most harm.

![Yearly trends](figures/01_yearly_trends.png)

## The question

Vision Zero programs measure success by **KSI** crashes (a crash in which someone was **K**illed or **S**eriously **I**njured, here "fatal" or "incapacitating injury"), not by total crashes. So the analysis asks:

1. Is serious harm going down, and is it going down for people walking and cycling?
2. Which crash types, causes, hours, speed limits and lighting conditions turn a crash into a KSI crash?
3. Where is serious harm concentrated, so that a limited budget can target corridors and areas?

## Key findings

All numbers come from `scripts/analyze.py` and are saved in `results/`.

1. **Serious harm is falling, but slowly and not evenly.** KSI crashes fell 30% from 2,255 in 2018 to 1,573 in 2025, and deaths fell from a peak of 165 in 2021 to 93 in 2025. Total crashes did not fall the same way (118,952 in 2018, 109,120 in 2025), so crashes became less severe: 19.0 KSI crashes per 1,000 crashes in 2018, 14.4 in 2025. Severity peaked in 2020 (22.0 per 1,000), the year total crashes dropped most.
2. **People walking and cycling carry a hugely unequal share.** Pedestrian and cyclist crashes are 4.2% of all crashes but 32.2% of KSI crashes and 29.2% of deaths. A pedestrian crash ends in death or serious injury 17.2% of the time, compared with 0.96% for a rear-end crash. Pedestrian and cyclist KSI crashes barely moved: 742 in 2018, 556 in 2025.
3. **Single-vehicle crashes into fixed objects are a hidden killer.** They are 4.8% of crashes but 21.9% of deaths (233 people), second only to pedestrian crashes (277 deaths).
4. **Night is far deadlier.** Between 22:00 and 04:59 there are 3.61 deaths per 1,000 crashes, six times the daytime rate of 0.60 (07:00 to 18:59). Crashes on dark but lighted roads produce 2.91 deaths per 1,000 crashes against 0.68 in daylight.
5. **Speed limit tracks severity.** The share of crashes that are KSI rises from 0.82% on 15 mph streets to 1.89% at 30 mph, 2.64% at 35 mph and 3.62% at 40 mph.
6. **Harm is concentrated.** On a grid of roughly 2 km cells, 47 of the 202 cells with any KSI crash hold half of all KSI crashes. The worst cell, in the downtown Loop and River North area, had 510 KSI crashes; the next three are on the West Side (around Austin and Garfield Park, judged from coordinates). Five arterials, Pulaski, Western, Cicero, Ashland and Halsted, each had between 391 and 479 KSI crashes.
7. **The cause field is weak evidence.** Police coded the primary cause as "unable to determine" for 39.7% of crashes. Among coded causes, failing to yield right-of-way leads, with 2,923 KSI crashes (18.2% of all KSI crashes), followed by failing to reduce speed (1,204) and disregarding traffic signals (1,074).

## Visuals

| | |
|---|---|
| ![Monthly KSI](figures/02_monthly_ksi.png) | ![Day x hour](figures/03_day_hour_heatmap.png) |
| ![Severity by hour](figures/04_severity_by_hour.png) | ![Crash types](figures/05_crash_type_shares.png) |
| ![Causes](figures/06_primary_causes.png) | ![Corridors](figures/07_top_corridors.png) |
| ![Hotspots](figures/08_ksi_hotspot_grid.png) | ![Speed and lighting](figures/09_speed_and_lighting.png) |

## Data

| | |
|---|---|
| Source | City of Chicago Data Portal, [Traffic Crashes - Crashes](https://data.cityofchicago.org/d/85ca-t3if) (dataset `85ca-t3if`), from the Chicago Police Department's electronic crash reports |
| Period | Crash dates 2018-01-01 to 2025-12-31 (citywide electronic reporting began in September 2017, so 2018 is the first complete year) |
| Pulled | December 22, 2026, through the portal's SoQL API |
| Terms | City of Chicago Data Portal terms of use (open data, free to reuse) |
| Files | `data/raw/q01` to `q09`: the nine aggregate tables used here (counts by year, month, day and hour, crash type, cause, lighting and speed limit, street, and a 0.02 degree KSI grid) |

**Why aggregates?** The analysis needs counts, not 878,000 individual records, so each table was computed by the city's API with a SoQL query. `scripts/fetch_aggregates.py` holds the exact queries and refreshes `data/raw/`. For this release, the responses were pulled in a web browser and saved as CSV/JSON, because the build environment could not reach the city's API directly; the refresh script was written to the same queries but has not been run from there.

**Integrity checks.** Every table is a different slice of the same records, so `analyze.py` stops with an error unless the totals agree. All 14 checks pass: 877,922 crashes, 16,017 KSI crashes and 1,063 deaths in every table that covers them, and the monthly totals match the yearly ones. The KSI grid holds 15,911 crashes (the 106 others have no usable coordinates), confirmed by a separate count query.

## Methods

- **Outcome:** KSI crash = `most_severe_injury` is FATAL or INCAPACITATING INJURY. Deaths = `injuries_fatal`.
- **Severity rates:** KSI crashes or deaths per crash, by group. Rates rather than counts separate "common" from "dangerous".
- **Trend:** monthly KSI with a 12-month rolling mean.
- **Hotspots:** KSI crashes binned to 0.02 x 0.02 degree cells (about 2.2 km north-south by 1.7 km east-west) and ranked; the concentration measure is how many cells hold 50% of KSI crashes.
- **Corridors:** KSI crashes grouped by street name.
- Lighting and speed-limit figures use the 847,071 crashes on streets with a standard posted limit (15 to 55 mph); the other 30,851 crashes record limits such as 0, 5 or 10 mph.

## Limitations

- **No exposure data.** Counts are not divided by traffic volume, miles driven or pedestrian counts. Busy streets will rank high partly because they are busy; Pulaski is long and heavily used. A next step is to join the Illinois DOT traffic counts (AADT) and street centerline lengths to get KSI per mile and per vehicle-mile, as the DataKind Vision Zero work did.
- **Police-reported crashes only.** Unreported crashes and injuries are missing, and "incapacitating" is the reporting officer's judgment at the scene.
- **Cause codes are weak.** 39.7% of crashes have no determined cause, and only the primary cause is used here.
- **Street names, not segments.** A whole street name such as "Western Ave" spans many kilometres; the corridor chart does not show where along it the harm is.
- **Grid, not neighborhoods.** Cells are a simple spatial binning. Neighborhood names in the findings come from reading the coordinates and are approximate.
- **2020 is unusual.** Pandemic traffic changes affect the trend.

## How to run

```bash
pip install -r requirements.txt
python scripts/fetch_aggregates.py   # optional: refresh data/raw/ from the city API
python scripts/analyze.py            # checks, results/ and figures/
jupyter notebook notebooks/walkthrough.ipynb
```

## Repository layout

```
data/raw/            nine aggregate tables from the city API (inputs)
scripts/             fetch_aggregates.py (API queries), analyze.py (checks, tables, charts)
results/             summary.json and CSV tables behind every number above
figures/             charts used in this README
notebooks/           walkthrough.ipynb (runs analyze.py and shows every table and chart)
```

## Inspiration and credit

This project was inspired by DataKind's volunteer Vision Zero work with Microsoft for New York, Seattle and New Orleans, which built collision-pattern and exposure models to help cities prioritize street safety projects ([Microsoft, 2017](https://blogs.microsoft.com/on-the-issues/2017/04/19/street-level-look-innovative-data-driven-partnership/)). This repository is an independent, original analysis of Chicago's public data; it is not affiliated with DataKind, Microsoft or the City of Chicago.

## Author

Dr. Hassan Zamir, School of Information Studies, Dominican University. See `CITATION.cff` to cite this work. Code is MIT licensed.
