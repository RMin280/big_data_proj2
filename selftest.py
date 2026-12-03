"""Offline checks of the hand-written logic. Run:  python selftest.py"""
from datetime import date

from assistant import validate
from common import haversine_km, month_number, number_check, point_in_polygon
from t3_llm_check import validate as t3_validate

# haversine: Times Square -> Empire State Building is about 1.1 km
assert 1.0 < haversine_km(40.7580, -73.9855, 40.7484, -73.9857) < 1.2
assert haversine_km(40.7, -74.0, 40.7, -74.0) == 0

# ray casting with a hole, and a MultiPolygon
square = {"type": "Polygon", "coordinates": [[[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]],
                                             [[4, 4], [6, 4], [6, 6], [4, 6], [4, 4]]]}
assert point_in_polygon(1, 1, square) and not point_in_polygon(5, 5, square) and not point_in_polygon(11, 5, square)
multi = {"type": "MultiPolygon", "coordinates": [square["coordinates"], [[[20, 20], [21, 20], [21, 21], [20, 20]]]]}
assert point_in_polygon(20.8, 20.2, multi) and not point_in_polygon(15, 15, multi)

# number check
src = "neighbourhood,avg_incidents,share_of_city_pct\nPrecinct 14,812.3,2.41\nPrecinct 75,701.0,2.08\nyears 2022-2024"
assert number_check("Precinct 14 averaged 812.3 incidents (2.41%) in 2022-2024.", src) == []
assert number_check("Precinct 14 averaged 900 incidents.", src) == [900.0]
assert number_check("Precinct 75 had 1,000 incidents", src) == [1000.0]

# month parsing
assert month_number("July") == 7 and month_number("dec") == 12 and month_number(3) == 3

# assistant JSON validation: bad values become None so the app asks instead of guessing
today = date(2026, 12, 2)
d = validate({"intents": ["hotel", "bogus"], "city": "New York", "check_in": "2027-03-12", "nights": "2",
              "guests": 2, "max_price_per_night": 150, "month": None, "preferences": None}, today)
assert d["intents"] == ["hotel"] and d["nights"] == 2 and d["month"] == 3 and d["check_in"] == "2027-03-12"
d = validate({"intents": [], "check_in": "2020-01-01", "nights": -1, "month": "July"}, today)
assert d["intents"] == ["out_of_scope"] and d["check_in"] is None and d["nights"] is None and d["month"] == 7

# Task 3 validation drops malformed entries and records invented names
good, invented = t3_validate({"neighbourhoods": [
    {"name": "Precinct 1", "rating": 3, "incidents_per_month": 300},
    {"name": "Precinct 2", "rating": 7, "incidents_per_month": 10},
    {"name": "Hogwarts", "rating": 1, "incidents_per_month": 1}]}, {"Precinct 1", "Precinct 2"})
assert good == {"Precinct 1": (3, 300.0)} and invented == ["Hogwarts"]

print("selftest OK")
