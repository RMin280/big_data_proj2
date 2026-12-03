"""Task 4: hotel search, prices by booking site, cheapest option and nearby alternatives.

Run:  python t4_hotels.py --check-in 2027-07-10 --nights 3 --guests 2 --budget 250
Out:  outputs/t4_hotels.csv, outputs/t4_nearby.csv

TODO(team): run after Task 1 (cheapest() needs the Task 2 top-5). SerpApi backup not implemented; falls back to cache. See TODO.md #6.
"""
import argparse
import json
from datetime import date, timedelta

import pandas as pd
from tqdm import tqdm

from common import CACHE, OUT, age_label, cached_request, haversine_km, load_precincts, neighbourhood_of
from t2_outlook import top5_names

LOCATION_KEY = "g60763"  # New York City on Xotelo / TripAdvisor
SOURCE = "Xotelo API (data.xotelo.com), nightly prices by booking site"


def list_hotels(n=100):
    hotels, offset = [], 0
    while len(hotels) < n:
        data, _, _ = cached_request("xotelo_list", "GET", "https://data.xotelo.com/api/list",
                                    params={"location_key": LOCATION_KEY, "offset": offset, "limit": 100, "sort": "best_value"})
        page = (data.get("result") or {}).get("list") or []
        hotels += [h for h in page if (h.get("geo") or {}).get("latitude")]
        if len(page) < 100:
            break
        offset += 100
    precincts = load_precincts()
    return [{"hotel": h["name"], "hotel_key": h["key"], "lat": h["geo"]["latitude"], "lon": h["geo"]["longitude"],
             "neighbourhood": neighbourhood_of(h["geo"]["latitude"], h["geo"]["longitude"], precincts)}
            for h in hotels[:n]]


API_DOWN = {"down": False}


def _cached_rates_for(hotel_key, chk_in):
    """Any saved rates for this hotel, same dates first, then newest. Used when the API is down."""
    found = []
    for f in (CACHE / "xotelo_rates").glob("*.json"):
        saved = json.loads(f.read_text(encoding="utf-8"))
        p = saved["request"]["params"]
        if p["hotel_key"] == hotel_key:
            found.append((p["chk_in"] == chk_in, saved["retrieved_at"], saved))
    return max(found, key=lambda t: t[:2])[2] if found else None


def get_rates(hotel_key, chk_in, chk_out, adults, refresh=False):
    """Returns (rates list, retrieved_at, source label)."""
    params = {"hotel_key": hotel_key, "chk_in": chk_in, "chk_out": chk_out, "adults": adults}
    try:
        if API_DOWN["down"]:
            raise RuntimeError("down")
        data, at, hit = cached_request("xotelo_rates", "GET", "https://data.xotelo.com/api/rates", params=params, refresh=refresh)
        source = f"cached ({age_label(at)})" if hit else "live"
    except RuntimeError:
        API_DOWN["down"] = True  # don't wait on retries for every remaining hotel
        saved = _cached_rates_for(hotel_key, chk_in)
        if not saved:
            return [], None, "hotel API unavailable, no cached price"
        data, at = saved["response"], saved["retrieved_at"]
        p = saved["request"]["params"]
        source = f"hotel API unavailable - cached price ({age_label(at)}, for check-in {p['chk_in']})"
    return (data.get("result") or {}).get("rates") or [], at, source


def search(check_in, nights, guests, limit=None, refresh=False, hotels=None):
    """One row per hotel with a price. Prices are Xotelo's nightly rate per site; total = rate * nights."""
    chk_out = (date.fromisoformat(check_in) + timedelta(days=nights)).isoformat()
    API_DOWN["down"] = False
    rows = []
    for h in tqdm((hotels or list_hotels())[:limit], desc="Pricing hotels", unit=" hotel"):
        rates, at, source = get_rates(h["hotel_key"], check_in, chk_out, guests, refresh)
        prices = {r["name"]: r["rate"] for r in rates if isinstance(r.get("rate"), (int, float)) and r["rate"] > 0}
        if not prices:
            continue
        site = min(prices, key=prices.get)
        rows.append({**h, **{f"price_{k}": v for k, v in prices.items()}, "cheapest_site": site,
                     "cheapest_price": prices[site], "total": prices[site] * nights,
                     "check_in": check_in, "nights": nights, "guests": guests,
                     "retrieved_at": at, "price_source": source})
    return pd.DataFrame(rows)


def cheapest(df, budget, month):
    """(cheapest within budget, cheapest within budget outside the Task 2 top-5 for that month)."""
    ok = df[df.cheapest_price <= budget].sort_values("cheapest_price")
    calm = ok[~ok.neighbourhood.isin(top5_names(month))]
    return (ok.iloc[0] if len(ok) else None), (calm.iloc[0] if len(calm) else None)


def nearby(df, hotel_name, km=2.0):
    ref = df[df.hotel == hotel_name].iloc[0]
    d = df.assign(distance_km=[round(haversine_km(ref.lat, ref.lon, la, lo), 2) for la, lo in zip(df.lat, df.lon)])
    d = d[(d.hotel != hotel_name) & (d.distance_km <= km)].sort_values("cheapest_price")
    return d.assign(near_hotel=hotel_name)[["near_hotel", "hotel", "cheapest_price", "cheapest_site", "distance_km",
                                            "neighbourhood", "retrieved_at", "price_source"]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-in", default="2027-07-10")
    ap.add_argument("--nights", type=int, default=3)
    ap.add_argument("--guests", type=int, default=2)
    ap.add_argument("--budget", type=float, default=250)
    ap.add_argument("--limit", type=int, default=None, help="only price the first N hotels")
    ap.add_argument("--refresh", action="store_true", help="ignore cache and call the API again")
    a = ap.parse_args()

    df = search(a.check_in, a.nights, a.guests, a.limit, a.refresh)
    df.to_csv(OUT / "t4_hotels.csv", index=False)
    print(f"{len(df)} hotels with prices ({SOURCE})")
    month = int(a.check_in[5:7])
    best, calm = cheapest(df, a.budget, month)
    for label, row in (("cheapest within budget", best), ("cheapest within budget outside top-5 areas", calm)):
        print(f"{label}: " + (f"{row.hotel} ${row.cheapest_price}/night on {row.cheapest_site}, "
                              f"total ${row.total}, {row.neighbourhood}, {row.price_source}" if row is not None else "none"))
    picks = [r.hotel for r in (best, calm) if r is not None] or list(df.hotel[:1])
    picks = list(dict.fromkeys(picks + list(df.hotel)))[:2]  # two distinct hotels
    pd.concat([nearby(df, p) for p in picks]).to_csv(OUT / "t4_nearby.csv", index=False)


if __name__ == "__main__":
    main()
