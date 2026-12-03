"""Task 5: the natural-language assistant (no UI here; app.py and t7_eval.py call respond()).

TODO(team): write the extraction prompt, JSON validation, follow-up/decline logic, tool calls and the
grounded answer. See TODO.md B5.
"""
APP_HOTEL_LIMIT = 20  # hotels priced per live search in the app, so it finishes in about a minute


def respond(details, message, today=None, live=False):
    """One chat turn.

    details: fields collected so far (city, check_in, nights, guests, max_price_per_night, month, preferences).
    Returns (updated details, reply) where reply is a dict that app.py and t7_eval.py read:
      kind: "answer" | "ask" | "decline"
      text: what to show the user
      tables: list of (title, DataFrame, source string) to show under the answer
      passed: True/False if the number check ran, else None
      api_calls: real network calls made during this turn
    TODO(team).
    """
    raise NotImplementedError
