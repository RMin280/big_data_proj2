"""Task 3: what do LLMs claim about incidents per precinct, and how close is it to the data?

Run:  python t3_llm_check.py
Out:  outputs/t3_llm_answers.json, outputs/t3_comparison.csv, outputs/t3_metrics.txt

TODO(team): write every function (incl. your own Spearman). Needs GROQ + second-model keys. See TODO.md B3.
"""


def validate(obj, names):
    """Check the LLM's JSON; return (valid entries by name, invented names). TODO(team)."""
    raise NotImplementedError


def ask(provider, names, real, with_data):
    """Your prompt, without or with the real monthly averages as CSV; validate, retry once. TODO(team)."""
    raise NotImplementedError


def spearman(x, y):
    """Your own Spearman rank correlation (ties -> average ranks, then Pearson on ranks). TODO(team)."""
    raise NotImplementedError


def metrics(good, invented, real):
    """Spearman, top-5 overlap, median % error, skipped and invented neighbourhoods. TODO(team)."""
    raise NotImplementedError


def main():
    """4 runs (2 models x without/with data) -> the three output files. Show progress with tqdm. TODO(team)."""
    raise NotImplementedError


if __name__ == "__main__":
    main()
