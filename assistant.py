"""Task 5: the natural-language assistant (no UI here; app.py and t7_eval.py call respond())."""
import json
from datetime import date

import pandas as pd

from common import API_CALLS, MONTHS, grounded_summary, llm, month_number, parse_json_reply

INTENTS = {"hotel", "outlook", "best_month", "places", "out_of_scope"}
REQUIRED = {"hotel": ["check_in", "nights", "guests", "max_price_per_night"],
            "outlook": ["month"], "places": ["month"], "best_month": []}
NYC = {"new york", "new york city", "nyc", "ny", "manhattan", "brooklyn", "queens", "bronx", "the bronx", "staten island"}
APP_HOTEL_LIMIT = 20  # hotels priced per live search, so it finishes in about a minute
QUESTIONS = {"check_in": "what date do you check in", "nights": "how many nights",
             "guests": "how many guests", "max_price_per_night": "your maximum price per night",
             "month": "which month you are interested in"}

EXTRACT_SYSTEM = (
    "You turn a traveler's message into JSON for a New York City trip planner. Today is {today}. "
    "You get the details collected so far and the new message; return the UPDATED details as JSON only, with "
    'exactly these keys: {{"intents": [..], "city": str|null, "check_in": "YYYY-MM-DD"|null, "nights": int|null, '
    '"guests": int|null, "max_price_per_night": number|null, "month": int 1-12|null, "preferences": str|null}}. '
    "intents is a list from: hotel (find/compare hotels or prices), outlook (which areas had more or fewer "
    "reported incidents in a month), best_month (best time to visit), places (places to visit, best "
    "neighbourhoods), out_of_scope (anything else, e.g. not about travel). Use null for anything the user has "
    "not said; never guess. Resolve relative dates ('next weekend', '12 March') to the next future date. "
    "Keep earlier details unless the user changes them. Put other wishes (area, hotel name, booking sites, "
    "'museums') in preferences.")

ANSWER_SYSTEM = (
    "You are SafeStay, a New York City trip-planning assistant. Answer the traveler's request using ONLY the "
    "facts JSON given. Every number you write must appear in the facts; do not calculate new numbers. Mention when "
    "hotel prices were retrieved. Say 'reported incidents', never 'dangerous' or 'unsafe'. You only search and "
    "compare prices; you never book. Be concise (max 200 words).")


def _num(v, cast, lo, hi):
    try:
        v = cast(v)
        return v if lo <= v <= hi else None
    except (TypeError, ValueError):
        return None


def validate(obj, today):
    """Check every field; anything invalid becomes None (so we ask instead of guessing)."""
    if not isinstance(obj, dict):
        raise ValueError("not a JSON object")
    intents = [i for i in (obj.get("intents") or []) if i in INTENTS] if isinstance(obj.get("intents"), list) else []
    d = {"intents": intents or ["out_of_scope"],
         "city": obj.get("city") if isinstance(obj.get("city"), str) else None,
         "nights": _num(obj.get("nights"), int, 1, 30),
         "guests": _num(obj.get("guests"), int, 1, 10),
         "max_price_per_night": _num(obj.get("max_price_per_night"), float, 1, 100000),
         "preferences": obj.get("preferences") if isinstance(obj.get("preferences"), str) else None,
         "check_in": None, "month": None}
    try:
        ci = date.fromisoformat(str(obj.get("check_in")))
        if today < ci <= date(today.year + 1, today.month, 28):  # Xotelo only prices bookable dates (~11 months)
            d["check_in"] = ci.isoformat()
    except ValueError:
        pass
    try:
        d["month"] = month_number(obj["month"]) if obj.get("month") is not None else None
        if d["month"] is not None and not 1 <= d["month"] <= 12:
            d["month"] = None
    except ValueError:
        pass
    if d["month"] is None and d["check_in"]:
        d["month"] = int(d["check_in"][5:7])
    return d


def extract(details, message, today):
    system = EXTRACT_SYSTEM.format(today=today.isoformat())
    user = f"Details so far: {json.dumps(details)}\nNew message: {message}"
    reply = llm(system, user)
    try:
        return validate(parse_json_reply(reply), today)
    except ValueError:  # one retry; json.JSONDecodeError is a ValueError
        return validate(parse_json_reply(llm(system, user + "\nReply with the JSON object only.")), today)


def run_tools(d, live=False):
    """Run Tasks 2/4/6/8 for the request. Returns (facts dict for the LLM, tables for the screen)."""
    from t2_outlook import SOURCE as T2_SRC, lists
    from t4_hotels import SOURCE as T4_SRC, cheapest, nearby, search
    from t6_best_month import SOURCE as T6_SRC, best_months
    from t8_places import SOURCE as T8_SRC, TOP10_COLS, load_hotels, rank_places

    facts = {"request": {k: v for k, v in d.items() if v is not None}}
    tables = []
    if "outlook" in d["intents"] or "hotel" in d["intents"]:
        t = lists(d["month"])
        facts["outlook_" + MONTHS[d["month"] - 1]] = t.to_csv(index=False)
        tables.append((f"Reported incidents by precinct, {MONTHS[d['month'] - 1]}", t, T2_SRC))
    if "hotel" in d["intents"]:
        df = search(d["check_in"], d["nights"], d["guests"], APP_HOTEL_LIMIT, refresh=live)
        if df.empty:
            facts["hotels"] = "No hotel prices available (hotel API down and nothing cached)."
        else:
            best, calm = cheapest(df, d["max_price_per_night"], d["month"])
            ok = df[df.cheapest_price <= d["max_price_per_night"]].sort_values("cheapest_price")
            cols = ["hotel", "neighbourhood", "cheapest_price", "cheapest_site", "total", "retrieved_at", "price_source"]
            cols += [c for c in df.columns if c.startswith("price_") and c != "price_source"]
            facts["hotels_within_budget"] = ok[cols].head(10).to_csv(index=False)
            facts["cheapest_within_budget"] = best.hotel if best is not None else None
            facts["cheapest_within_budget_outside_top5_incident_areas"] = calm.hotel if calm is not None else None
            # Reference hotel for "nearby": one named in preferences, else the cheapest within budget.
            pref = (d.get("preferences") or "").lower().replace("near ", "").strip()
            named = [h for h in df.hotel if pref and (h.lower() in pref or pref in h.lower())]
            ref = named[0] if named else (best.hotel if best is not None else None)
            if ref:
                nb = nearby(df, ref)
                facts[f"hotels_within_2km_of_{ref}"] = nb.head(10).to_csv(index=False)
                tables.append((f"Hotels within 2 km of {ref}", nb, T4_SRC))
            tables.insert(0, ("Hotels within budget", ok[cols], T4_SRC))
    if "best_month" in d["intents"]:
        t = best_months()
        facts["best_months"] = t.to_csv(index=False)
        tables.append(("Best months to visit", t, T6_SRC))
    if "places" in d["intents"]:
        a, nb = rank_places(d["month"], load_hotels(), d.get("max_price_per_night"))
        facts["top10_places"] = a.head(10)[TOP10_COLS].to_csv(index=False)
        facts["top5_neighbourhoods"] = nb.head(5).to_csv(index=False)
        tables += [("Top 10 places to visit", a.head(10)[TOP10_COLS], T8_SRC), ("Top 5 neighbourhoods", nb.head(5), T8_SRC)]
    return facts, tables


def respond(details, message, today=None, live=False):
    """One turn. Returns (updated details, reply dict with kind/text/tables/passed/api_calls)."""
    today = today or date.today()
    calls0 = API_CALLS["count"]
    d = extract(details, message, today)
    reply = {"kind": "answer", "tables": [], "passed": None}

    city_ok = d["city"] is None or d["city"].strip().lower() in NYC
    if not city_ok or d["intents"] == ["out_of_scope"]:
        reply.update(kind="decline", text=(
            f"Sorry, I only cover New York City, not {d['city']}." if not city_ok else
            "Sorry, I can only help with New York City hotels, reported incidents by month, the best month "
            "to visit and places to visit."))
        return d, {**reply, "api_calls": API_CALLS["count"] - calls0}

    d["intents"] = [i for i in d["intents"] if i != "out_of_scope"]
    missing = list(dict.fromkeys(f for i in d["intents"] for f in REQUIRED[i] if d.get(f) is None))
    if missing:
        reply.update(kind="ask", text="Happy to help! Could you tell me " + ", ".join(QUESTIONS[f] for f in missing) + "?")
        return d, {**reply, "api_calls": API_CALLS["count"] - calls0}

    facts, tables = run_tools(d, live)
    facts_text = json.dumps(facts, indent=1, default=str)
    text, bad = grounded_summary(ANSWER_SYSTEM, f"Traveler's request: {message}\n\nFacts:\n{facts_text}")
    reply.update(tables=tables, passed=text is not None,
                 text=text or "I could not write a summary that only uses checked numbers, so here are the tables.")
    return d, {**reply, "api_calls": API_CALLS["count"] - calls0}
