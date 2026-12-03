"""Task 6: best month to visit = comfortable temperature + fewer reported incidents.

Scoring rule (0..1, higher is better):
    score = 0.6 * (1 - temp_distance / max_temp_distance) + 0.4 * (1 - (incidents - min) / (max - min))
Temperature gets more weight because it swings widely across the year and matters to every visitor, while the
city's monthly incident total moves much less (check the spread in t6_best_months.csv before the report).

Run:  python t6_best_month.py
Out:  outputs/t6_best_months.csv

TODO(team): copy the scoring rule + justification above into the report. See TODO.md #7.
"""
import pandas as pd

from common import CITY, MONTHS, OUT, ROOT
from t2_outlook import load_monthly

SOURCE = "city_temperature.csv (Homework 2/4, 2020-2024) and Task 1 incidents 2022-2024"


def best_months():
    t = pd.read_csv(ROOT / "data" / "city_temperature.csv")
    t = t[(t.City == CITY) & t.Year.between(2020, 2024) & (t.AvgTemperature > -99)]  # -99 marks a missing day
    temp = t.groupby("Month").AvgTemperature.mean()
    inc = load_monthly().groupby(["year", "month"]).incidents.sum().groupby("month").mean()
    df = pd.DataFrame({"month": MONTHS, "avg_temp_f": temp.round(1).values,
                       "distance_from_70f": (temp - 70).abs().round(1).values,
                       "avg_monthly_incidents": inc.round(0).astype(int).values})
    d, i = df.distance_from_70f, df.avg_monthly_incidents
    df["score"] = (0.6 * (1 - d / d.max()) + 0.4 * (1 - (i - i.min()) / (i.max() - i.min()))).round(3)
    df = df.sort_values("score", ascending=False).reset_index(drop=True)
    df["rank"] = df.index + 1
    return df


def main():
    df = best_months()
    df.to_csv(OUT / "t6_best_months.csv", index=False)
    print(df.to_string(index=False))
    print("Recommended:", ", ".join(df.month[:3]))


if __name__ == "__main__":
    main()
