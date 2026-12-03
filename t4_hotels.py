"""Task 4: hotel search, prices by booking site, cheapest option and nearby alternatives.

Run:  python t4_hotels.py --check-in 2027-07-10 --nights 3 --guests 2 --budget 250
Out:  outputs/t4_hotels.csv, outputs/t4_nearby.csv

TODO(team): write every function. Needs Task 1/2 output for cheapest(). See TODO.md B4.
"""
import argparse

LOCATION_KEY = "g60763"  # New York City on Xotelo (Appendix A)
SOURCE = "Xotelo API (data.xotelo.com), nightly prices by booking site"


def list_hotels(n=100):
    """At least 50 hotels: name, key, lat, lon, neighbourhood (your ray casting). TODO(team)."""
    raise NotImplementedError


def get_rates(hotel_key, chk_in, chk_out, adults, refresh=False):
    """Rates by site -> (rates, retrieved_at, source label). If the API is down, say so and fall back to
    cached prices labelled with their age. TODO(team)."""
    raise NotImplementedError


def search(check_in, nights, guests, limit=None, refresh=False, hotels=None):
    """DataFrame, one row per hotel: price per site, cheapest site, total, retrieval time, source.
    Show progress with tqdm. TODO(team)."""
    raise NotImplementedError


def cheapest(df, budget, month):
    """(cheapest within budget, cheapest within budget outside the Task 2 top 5). TODO(team)."""
    raise NotImplementedError


def nearby(df, hotel_name, km=2.0):
    """Every other hotel within km (your haversine), cheapest first. TODO(team)."""
    raise NotImplementedError


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-in", default="2027-07-10")
    ap.add_argument("--nights", type=int, default=3)
    ap.add_argument("--guests", type=int, default=2)
    ap.add_argument("--budget", type=float, default=250)
    ap.add_argument("--limit", type=int, default=None, help="only price the first N hotels")
    ap.add_argument("--refresh", action="store_true", help="ignore cache and call the API again")
    a = ap.parse_args()
    # TODO(team): search(), write t4_hotels.csv, print cheapest(), write t4_nearby.csv for 2 hotels.
    raise NotImplementedError


if __name__ == "__main__":
    main()
