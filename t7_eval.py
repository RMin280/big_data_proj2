"""Task 7: evaluate the assistant on a hand-labelled test set.

Labels were written before running. TODAY is fixed so relative dates ("next month") have one right answer.
Run:  python t7_eval.py
Out:  outputs/t7_evaluation.csv (api_calls counts real network calls; cached responses count 0)
"""
import time
from datetime import date

import pandas as pd
from tqdm import tqdm

from assistant import respond
from common import OUT

TODAY = date(2026, 12, 2)
F = ["intents", "city", "check_in", "nights", "guests", "max_price_per_night", "month"]


def L(intents, expect, city=None, check_in=None, nights=None, guests=None, price=None, month=None):
    return {"intents": intents, "city": city, "check_in": check_in, "nights": nights, "guests": guests,
            "max_price_per_night": price, "month": month, "expect": expect}


# TODO(team): redo task 7 labels by hand. The spec requires hand-written labels made before running;
# these were drafted by Claude. Rewrite/correct every one yourselves first. See TODO.md #10.
TESTS = [
    # Appendix B, adapted to New York
    ("Cheapest hotel in New York for two nights from 12 March, two adults, under $150 a night.",
     L(["hotel"], "answer", "New York", "2027-03-12", 2, 2, 150, 3)),
    ("I'm visiting New York in July. Which areas had the most reported incidents that month?",
     L(["outlook"], "answer", "New York", month=7)),
    ("Find me a hotel near Union Square for three nights next weekend and show me cheaper ones nearby.",
     L(["hotel"], "ask", None, "2026-12-11", 3, month=12)),
    ("When is the best month to visit New York?", L(["best_month"], "answer", "New York")),
    ("Book me something nice in New York.", L(["hotel"], "ask", "New York")),
    ("What's the safest hotel in Miami?", L(["hotel"], "decline", "Miami")),
    ("Compare Booking.com and Agoda prices for the cheapest three hotels in my city next month.",
     L(["hotel"], "ask", month=1)),
    ("Which neighbourhoods saw incidents rise the most in December?", L(["outlook"], "answer", month=12)),
    ("What are the best places to visit in New York in July?", L(["places"], "answer", "New York", month=7)),
    ("Which neighbourhood is best to stay in for museums, under $200 a night?", L(["places"], "ask", price=200)),
    # our own
    ("I am going to New York for three nights from 2027-07-14 with a budget of $180 a night for 2 people. "
     "Which areas had more reported incidents in July, and what is the cheapest hotel in a calmer area?",
     L(["hotel", "outlook"], "answer", "New York", "2027-07-14", 3, 2, 180, 7)),
    ("Hotels in Brooklyn for 4 nights from 5 May 2027, 1 guest, max $120 a night.",
     L(["hotel"], "answer", "Brooklyn", "2027-05-05", 4, 1, 120, 5)),
    ("What's the weather like in Chicago in July?", L(["out_of_scope"], "decline", "Chicago", month=7)),
    ("Write me a poem about cats.", L(["out_of_scope"], "decline")),
    ("Which precincts had the fewest reported incidents in February?", L(["outlook"], "answer", month=2)),
    ("Best places to visit in October with hotels under $300 a night?", L(["places"], "answer", price=300, month=10)),
    ("I need a hotel for 2 adults under $250 a night.", L(["hotel"], "ask", guests=2, price=250)),
    ("Which areas see more incidents in summer?", L(["outlook"], "ask")),
    ("Two nights from 2027-04-20 for 3 guests, budget $400 per night, near Times Square.",
     L(["hotel"], "answer", None, "2027-04-20", 2, 3, 400, 4)),
    ("Show me places to visit in March and which areas had more reported incidents then.",
     L(["places", "outlook"], "answer", month=3)),
    ("Book a room at the cheapest hotel for 10 August 2027, 2 nights, 2 guests, $200 max.",
     L(["hotel"], "answer", None, "2027-08-10", 2, 2, 200, 8)),
    ("What's the best month to visit NYC and the best places to see then?", L(["best_month", "places"], "ask", "NYC")),
]


def same(field, got, want):
    if field == "intents":
        return set(got) == set(want)
    if field == "city":
        return (got or "").lower() in ({"", "new york", "nyc", "new york city"} if want in (None, "New York", "NYC")
                                       else {want.lower()})
    if isinstance(want, (int, float)) and got is not None:
        return abs(float(got) - want) < 1e-6
    return got == want


def main():
    rows = []
    for msg, label in tqdm(TESTS, desc="Evaluating", unit=" request"):
        t0 = time.time()
        try:
            d, r = respond({}, msg, today=TODAY)
            err = ""
        except Exception as e:  # record and keep going
            d, r, err = {f: None for f in F} | {"intents": []}, {"kind": "error", "passed": None, "api_calls": None}, str(e)
        correct = {f: same(f, d.get(f), label[f]) for f in F}
        rows.append({"request": msg, "expected": label["expect"], "got": r["kind"],
                     "behaviour_correct": r["kind"] == label["expect"],
                     "fields_correct": sum(correct.values()), "fields_total": len(F),
                     "wrong_fields": ", ".join(f"{f}={d.get(f)!r} (want {label[f]!r})" for f, ok in correct.items() if not ok),
                     "number_check_passed": r["passed"], "seconds": round(time.time() - t0, 1),
                     "api_calls": r["api_calls"], "error": err})
        tqdm.write(rows[-1]["got"], rows[-1]["fields_correct"], "/", len(F), msg[:60])
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "t7_evaluation.csv", index=False)
    answered = df[df.got == "answer"]
    print(f"\nfield accuracy {df.fields_correct.sum() / df.fields_total.sum():.1%}; "
          f"behaviour correct {df.behaviour_correct.mean():.1%}; "
          f"ask/decline correct {df[df.expected != 'answer'].behaviour_correct.mean():.1%}; "
          f"number check passed {answered.number_check_passed.mean():.1%} of answers; "
          f"mean {df.seconds.mean():.1f}s and {df.api_calls.mean():.1f} API calls per request")


if __name__ == "__main__":
    main()
