"""Re-run the nine aggregate queries behind this analysis against the City of Chicago API.

Source: City of Chicago Data Portal, "Traffic Crashes - Crashes" (dataset 85ca-t3if)
        https://data.cityofchicago.org/d/85ca-t3if
API:    Socrata SODA 2.1, SoQL queries; no key needed for this volume.

The published results were produced from responses pulled on 2026-12-22. Running
this script refreshes data/raw/ with current data (the portal is updated daily and
older records are sometimes amended, so counts can shift slightly).

Usage:  python scripts/fetch_aggregates.py
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import requests

API = "https://data.cityofchicago.org/resource/85ca-t3if.json"
RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
WHERE = "crash_date >= '2018-01-01' AND crash_date < '2026-01-01'"
KSI = "most_severe_injury in('FATAL','INCAPACITATING INJURY')"
KSI_SUM = f"sum(case({KSI},1,true,0)) as k"
HEADERS = {"User-Agent": "chicago-vision-zero-crashes research script"}


def soql(select: str, where: str = WHERE, group: str | None = None,
         order: str | None = None, limit: int = 50000) -> pd.DataFrame:
    params = {"$select": select, "$where": where, "$limit": limit}
    if group:
        params["$group"] = group
    if order:
        params["$order"] = order
    r = requests.get(API, params=params, headers=HEADERS, timeout=300)
    r.raise_for_status()
    return pd.DataFrame(r.json())


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    num = lambda d, cols: d.astype({c: float for c in cols}).astype({c: int for c in cols})

    q1 = soql("date_extract_y(crash_date) as y,count(*) as n,sum(injuries_total) as inj,"
              "sum(injuries_fatal) as fat,sum(injuries_incapacitating) as inc", group="y", order="y")
    (RAW / "q01_by_year.json").write_text(json.dumps(q1.to_dict("records")))

    q2 = num(soql("crash_day_of_week as d,crash_hour as h,count(*) as n", group="d,h"), ["d", "h", "n"])
    q2 = q2.pivot(index="d", columns="h", values="n").sort_index()
    q2.columns = [f"h{h}" for h in q2.columns]
    q2.index.name = "dow"
    q2.to_csv(RAW / "q02_dow_hour_all.csv")

    q3 = num(soql("crash_hour as h,count(*) as n,sum(injuries_fatal) as f",
                  where=f"{WHERE} AND {KSI}", group="h", order="h"), ["h", "n", "f"])
    q3.columns = ["hour", "ksi_crashes", "fatalities"]
    q3.to_csv(RAW / "q03_hour_ksi.csv", index=False)

    q4 = num(soql(f"first_crash_type as t,count(*) as n,{KSI_SUM},sum(injuries_fatal) as f",
                  group="t", order="n desc"), ["n", "k", "f"])
    q4.columns = ["first_crash_type", "crashes", "ksi_crashes", "fatalities"]
    q4.to_csv(RAW / "q04_crash_type.csv", index=False)

    q5 = num(soql(f"prim_contributory_cause as c,count(*) as n,{KSI_SUM},sum(injuries_fatal) as f",
                  group="c", order="k desc"), ["n", "k", "f"])
    q5.columns = ["prim_contributory_cause", "crashes", "ksi_crashes", "fatalities"]
    q5.to_csv(RAW / "q05_primary_cause.csv", index=False, sep="|")

    q6 = num(soql(f"lighting_condition as l,posted_speed_limit as s,count(*) as n,{KSI_SUM},"
                  "sum(injuries_fatal) as f",
                  where=f"{WHERE} AND posted_speed_limit in(15,20,25,30,35,40,45,55)",
                  group="l,s", order="l,s"), ["s", "n", "k", "f"])
    q6.columns = ["lighting_condition", "posted_speed_limit", "crashes", "ksi_crashes", "fatalities"]
    q6.to_csv(RAW / "q06_lighting_by_speed_limit.csv", index=False, sep="|")

    q7 = num(soql(f"street_name as s,count(*) as n,{KSI_SUM},sum(injuries_fatal) as f,"
                  "sum(case(first_crash_type in('PEDESTRIAN','PEDALCYCLIST'),1,true,0)) as v",
                  group="s", order="k desc", limit=25), ["n", "k", "f", "v"])
    q7.columns = ["street_name", "crashes", "ksi_crashes", "fatalities", "ped_bike_crashes"]
    q7.to_csv(RAW / "q07_top25_streets_ksi.csv", index=False)

    q8 = num(soql("floor(latitude*50) as a,floor(longitude*50) as o,count(*) as k",
                  where=f"{WHERE} AND {KSI} AND latitude>41.6 AND longitude<-87.5",
                  group="a,o", order="a,o"), ["a", "o", "k"])
    q8.columns = ["lat_bin", "lon_bin", "ksi_crashes"]
    q8.to_csv(RAW / "q08_ksi_grid_002deg.csv", index=False)

    q9 = num(soql(f"date_extract_y(crash_date) as y,date_extract_m(crash_date) as m,count(*) as n,"
                  f"{KSI_SUM},sum(case({KSI} and first_crash_type in('PEDESTRIAN','PEDALCYCLIST'),"
                  "1,true,0)) as v", group="y,m", order="y,m"), ["y", "m", "n", "k", "v"])
    q9.columns = ["year", "month", "crashes", "ksi_crashes", "ped_bike_ksi_crashes"]
    q9.to_csv(RAW / "q09_monthly.csv", index=False)
    print("refreshed", sorted(p.name for p in RAW.iterdir()))


if __name__ == "__main__":
    main()
