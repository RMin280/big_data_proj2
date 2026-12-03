"""Task 8: places to visit and best neighbourhoods for a month.

Run:  python t8_places.py July December --budget 250
Out:  outputs/t8_attractions_<month>.csv, outputs/t8_neighbourhoods_<month>.csv, outputs/t8_summary_<month>.md

TODO(team): write every function and define + justify both scoring rules. See TODO.md B8.
"""
SOURCE = ("Attractions © OpenStreetMap contributors (ODbL) via Overpass API; reported incidents from Task 1 "
          "(NYPD, 2022-2024); hotel prices from Task 4 (Xotelo, see retrieved_at)")
OVERPASS_URL = "https://overpass-api.de/api/interpreter"
TOP10_COLS = []  # TODO(team): the columns of the top-10 table shown in the app and sent to the LLM


def attractions():
    """>= 30 named attractions from Overpass with lat, lon, kind, has_wikipedia, neighbourhood. Cache it.
    TODO(team)."""
    raise NotImplementedError


def load_hotels():
    """The Task 4 output (outputs/t4_hotels.csv). TODO(team)."""
    raise NotImplementedError


def rank_places(month, hotels, budget=None):
    """(attractions with context + score sorted, neighbourhoods with stats + score sorted). TODO(team)."""
    raise NotImplementedError


def main():
    raise NotImplementedError  # TODO(team): per month, write the 3 output files (summary via grounded_summary)


if __name__ == "__main__":
    main()
