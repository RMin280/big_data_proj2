"""Task 8: places to visit and best neighbourhoods for a month.

Attraction score (higher is better):
    2 * has_wikipedia            well-known places have an article; strongest signal of interest
  + 0.5 if not a park            museums, galleries, viewpoints etc. over the ~thousands of small parks
  + min(hotels_within_1km, 10)/10    easy to stay nearby
  + (1 - incident percentile)    fewer reported incidents in its precinct that month (percentile among precincts)
Neighbourhood score:
    percentile(attractions) + percentile(hotels within budget) + (1 - percentile(avg reported incidents))
Only precincts with at least one attraction are ranked.

Run:  python t8_places.py July December --budget 250
Out:  outputs/t8_attractions_<month>.csv, outputs/t8_neighbourhoods_<month>.csv, outputs/t8_summary_<month>.md

TODO(team): run after Tasks 1 and 4; copy the scoring rules above into the report. See TODO.md #8.
"""
import argparse
from functools import lru_cache

import pandas as pd

from common import BBOX, MONTHS, OUT, cached_request, grounded_summary, haversine_km, load_precincts, month_number, neighbourhood_of
from t2_outlook import outlook

SOURCE = ("Attractions © OpenStreetMap contributors (ODbL) via Overpass API; reported incidents from Task 1 "
          "(NYPD, 2022-2024); hotel prices from Task 4 (Xotelo, see retrieved_at)")
TOURISM = "museum|gallery|viewpoint|zoo|aquarium|theme_park|attraction"


@lru_cache(maxsize=1)
def attractions():
    s, w, n, e = BBOX
    q = (f'[out:json][timeout:180];(nwr["tourism"~"^({TOURISM})$"]["name"]({s},{w},{n},{e});'
         f'nwr["leisure"="park"]["name"]({s},{w},{n},{e}););out center tags;')
    data, at, _ = cached_request("overpass", "POST", "https://overpass-api.de/api/interpreter", body={"data": q}, timeout=200)
    precincts = load_precincts()
    rows = []
    for el in data["elements"]:
        t = el.get("tags", {})
        lat, lon = el.get("lat") or el.get("center", {}).get("lat"), el.get("lon") or el.get("center", {}).get("lon")
        if lat is None or not t.get("name"):
            continue
        rows.append({"name": t["name"], "kind": t["tourism"] if t.get("tourism") in TOURISM.split("|") else "park", "lat": lat, "lon": lon,
                     "has_wikipedia": int("wikipedia" in t or "wikidata" in t),
                     "neighbourhood": neighbourhood_of(lat, lon, precincts), "osm_retrieved_at": at})
    df = pd.DataFrame(rows).dropna(subset=["neighbourhood"])  # drops places outside NYC (e.g. New Jersey)
    return df.sort_values("has_wikipedia", ascending=False).drop_duplicates("name").reset_index(drop=True)


def load_hotels():
    return pd.read_csv(OUT / "t4_hotels.csv")


def pct(s):
    return s.rank(pct=True)


def rank_places(month, hotels, budget=None):
    """Returns (all attractions with context and score, ranked neighbourhoods)."""
    o = outlook(month).set_index("neighbourhood")
    a = attractions().copy()
    a["avg_incidents_month"] = a.neighbourhood.map(o.avg_incidents).fillna(0)
    near_n, near_hotel, near_price = [], [], []
    for lat, lon in zip(a.lat, a.lon):
        d = hotels[[haversine_km(lat, lon, hl, ho) <= 1.0 for hl, ho in zip(hotels.lat, hotels.lon)]]
        near_n.append(len(d))
        best = d.nsmallest(1, "cheapest_price")
        near_hotel.append(best.hotel.iloc[0] if len(best) else None)
        near_price.append(best.cheapest_price.iloc[0] if len(best) else None)
    a["hotels_within_1km"], a["cheapest_nearby_hotel"], a["cheapest_nearby_price"] = near_n, near_hotel, near_price
    inc_pct = a.neighbourhood.map(pct(o.avg_incidents))
    a["score"] = (2 * a.has_wikipedia + 0.5 * (a.kind != "park") + a.hotels_within_1km.clip(upper=10) / 10
                  + (1 - inc_pct)).round(2)
    a = a.sort_values(["score", "has_wikipedia"], ascending=False).reset_index(drop=True)

    in_budget = hotels if budget is None else hotels[hotels.cheapest_price <= budget]
    nb = pd.DataFrame({"attractions": a.groupby("neighbourhood").size()})
    nb["avg_incidents_month"] = o.avg_incidents.reindex(nb.index)
    nb["hotels_in_budget"] = in_budget.groupby("neighbourhood").size().reindex(nb.index).fillna(0).astype(int)
    nb["median_price"] = in_budget.groupby("neighbourhood").cheapest_price.median().reindex(nb.index).round(0)
    nb["score"] = (pct(nb.attractions) + pct(nb.hotels_in_budget) + (1 - pct(nb.avg_incidents_month))).round(2)
    nb = nb.sort_values("score", ascending=False).rename_axis("neighbourhood").reset_index()
    return a, nb


SYSTEM = ("You write a short traveler-friendly summary of recommended places to visit and neighbourhoods "
          "(NYPD precincts) in New York City. Use ONLY numbers that appear in the data given. Describe areas "
          "by their reported incidents, never as 'dangerous', 'unsafe' or 'bad'; reported incidents are not the "
          "same as risk to a visitor. Max 180 words.")

TOP10_COLS = ["name", "kind", "neighbourhood", "has_wikipedia", "avg_incidents_month", "hotels_within_1km",
              "cheapest_nearby_hotel", "cheapest_nearby_price", "score"]


def payload(month, a, nb, budget):
    name = MONTHS[month_number(month) - 1]
    return (f"Month: {name}. Nightly budget: {budget if budget else 'none'}. avg_incidents_month is the precinct's "
            f"average reported incidents in {name} 2022-2024. Top 10 places to visit:\n{a.head(10)[TOP10_COLS].to_csv(index=False)}"
            f"\nTop 5 neighbourhoods:\n{nb.head(5).to_csv(index=False)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("months", nargs="*", default=["July", "December"])
    ap.add_argument("--budget", type=float, default=250)
    args = ap.parse_args()
    hotels = load_hotels()
    for month in args.months:
        name = MONTHS[month_number(month) - 1].lower()
        a, nb = rank_places(month, hotels, args.budget)
        a.to_csv(OUT / f"t8_attractions_{name}.csv", index=False)
        nb.to_csv(OUT / f"t8_neighbourhoods_{name}.csv", index=False)
        text = payload(month, a, nb, args.budget)
        summary, bad = grounded_summary(SYSTEM, text)
        body = summary or f"_LLM summary failed the number check ({bad}); table only._\n\n```\n{text}\n```"
        (OUT / f"t8_summary_{name}.md").write_text(f"# Places to visit in {name.title()}\n\n{body}\n\n_Source: {SOURCE}._\n",
                                                  encoding="utf-8")
        print(f"{name}: {len(a)} attractions, number check {'passed' if summary else 'FAILED'}")


if __name__ == "__main__":
    main()
