"""Task 7: evaluate the assistant on a hand-labelled test set.

Run:  python t7_eval.py
Out:  outputs/t7_evaluation.csv

TODO(team): adapt the requests to New York, write the correct JSON fields for each BY HAND before running,
add your own requests (>= 20 total), and write main(). See TODO.md B7.
"""

# Appendix B starter requests, copied from the spec. TODO(team): change city names / dates as the spec says
# (keep the Miami one), add your hand-written labels, and add your own requests.
TESTS = [
    "Cheapest hotel in Chicago for two nights from 12 March, two adults, under $150 a night.",
    "I'm visiting San Francisco in July. Which areas had the most reported incidents that month?",
    "Find me a hotel near Union Square for three nights next weekend and show me cheaper ones nearby.",
    "When is the best month to visit Seattle?",
    "Book me something nice in New York.",
    "What's the safest hotel in Miami?",
    "Compare Booking.com and Agoda prices for the cheapest three hotels in my city next month.",
    "Which neighbourhoods saw incidents rise the most in December?",
    "What are the best places to visit in Seattle in July?",
    "Which neighbourhood is best to stay in for museums, under $200 a night?",
]


def main():
    """Run each request through assistant.respond(), compare with your labels, write t7_evaluation.csv.
    Show progress with tqdm. TODO(team)."""
    raise NotImplementedError


if __name__ == "__main__":
    main()
