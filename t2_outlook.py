"""Task 2: monthly neighbourhood outlook.

Run:  python t2_outlook.py July December
Out:  outputs/t2_outlook_<month>.csv, outputs/t2_summary_<month>.md

TODO(team): write every function. Needs Task 1 output and GROQ_API_KEY. See TODO.md B2.
"""
import sys

SOURCE = "NYPD Complaint Data Historic (qgea-i56i), incidents 2022-2024, processed in Task 1"


def load_monthly():
    """Task 1 table as a full neighbourhood x year x month grid (missing months = 0). Cache it. TODO(team)."""
    raise NotImplementedError


def outlook(month):
    """One row per neighbourhood: avg incidents in the month, share of city, seasonal ratio,
    persons/property split. TODO(team)."""
    raise NotImplementedError


def lists(month):
    """The 15 rows: top 5 most incidents, top 5 seasonal increase, 5 fewest (with a 'list' column). TODO(team)."""
    raise NotImplementedError


def top5_names(month):
    """Set of the 5 neighbourhoods with the most incidents in the month (used by Task 4). TODO(team)."""
    raise NotImplementedError


def summarise(month, rows):
    """Your prompt + grounded_summary() on the 15 rows. TODO(team)."""
    raise NotImplementedError


def main(months):
    """Write t2_outlook_<month>.csv and t2_summary_<month>.md (table only if the number check fails). TODO(team)."""
    raise NotImplementedError


if __name__ == "__main__":
    main(sys.argv[1:] or ["July", "December"])
