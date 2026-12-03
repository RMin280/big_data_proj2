"""Task 2: monthly neighbourhood outlook.

Run:  python t2_outlook.py July December
Out:  outputs/t2_outlook_<month>.csv, outputs/t2_summary_<month>.md

TODO(team): needs Task 1 output and GROQ_API_KEY. See TODO.md #4.
"""
import sys
from functools import lru_cache

import pandas as pd

from common import MONTHS, OUT, grounded_summary, month_number

SOURCE = "NYPD Complaint Data Historic (qgea-i56i), incidents 2022-2024, processed in Task 1"


@lru_cache(maxsize=1)
def load_monthly():
    """Task 1 table on a full neighbourhood x year x month grid (months with no incidents = 0)."""
    df = pd.read_parquet(OUT / "neighbourhood_month.parquet")
    idx = pd.MultiIndex.from_product([sorted(df.neighbourhood.unique()), [2022, 2023, 2024], range(1, 13)],
                                     names=["neighbourhood", "year", "month"])
    cols = ["incidents", "persons", "property", "other"]
    return df.set_index(["neighbourhood", "year", "month"])[cols].reindex(idx, fill_value=0).reset_index()


def outlook(month):
    """Per-neighbourhood level, share and seasonal ratio for one month (all neighbourhoods)."""
    m = month_number(month)
    df = load_monthly()
    in_month = df[df.month == m].groupby("neighbourhood")[["incidents", "persons", "property"]].mean()
    overall = df.groupby("neighbourhood").incidents.mean()
    out = pd.DataFrame({
        "neighbourhood": in_month.index,
        "avg_incidents": in_month.incidents.round(1).values,
        "share_of_city_pct": (100 * in_month.incidents / in_month.incidents.sum()).round(2).values,
        "seasonal_ratio": (in_month.incidents / overall).round(2).values,
        "avg_persons": in_month.persons.round(1).values,
        "avg_property": in_month.property.round(1).values,
    })
    return out


def lists(month):
    """The 15 rows: 5 most incidents, 5 largest seasonal increase, 5 fewest."""
    o = outlook(month)
    parts = [o.nlargest(5, "avg_incidents").assign(list="most incidents"),
             o.nlargest(5, "seasonal_ratio").assign(list="largest seasonal increase"),
             o.nsmallest(5, "avg_incidents").assign(list="fewest incidents")]
    return pd.concat(parts)[["list"] + list(o.columns)]


def top5_names(month):
    return set(outlook(month).nlargest(5, "avg_incidents").neighbourhood)


SYSTEM = ("You write short, traveler-friendly summaries of police incident data for New York City. "
          "Neighbourhoods are NYPD police precincts. Use ONLY numbers that appear in the data given; do not "
          "compute new numbers, round differently or add facts. Say 'reported incidents', never 'dangerous' "
          "or 'unsafe'. Note that reported incidents are not the same as risk to a visitor. Max 150 words.")


def summarise(month, rows):
    name = MONTHS[month_number(month) - 1]
    payload = (f"Month: {name}. Averages are per {name} across 2022, 2023 and 2024. "
               f"seasonal_ratio above 1 means incidents rise in {name}. Each list has 5 neighbourhoods.\n\n" + rows.to_csv(index=False))
    return grounded_summary(SYSTEM, payload)


def main(months):
    for month in months:
        name = MONTHS[month_number(month) - 1]
        rows = lists(month)
        rows.to_csv(OUT / f"t2_outlook_{name.lower()}.csv", index=False)
        summary, bad = summarise(month, rows)
        body = summary if summary else (f"_LLM summary failed the number check (unsupported numbers: {bad}); "
                                        "showing the table only._\n\n```\n" + rows.to_csv(index=False) + "```")
        (OUT / f"t2_summary_{name.lower()}.md").write_text(
            f"# Reported incidents in {name}\n\n{body}\n\n_Source: {SOURCE}._\n", encoding="utf-8")
        print(f"{name}: number check {'passed' if summary else 'FAILED'}")


if __name__ == "__main__":
    main(sys.argv[1:] or ["July", "December"])
