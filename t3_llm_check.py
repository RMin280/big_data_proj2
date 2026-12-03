"""Task 3: what do LLMs claim about incidents per precinct, and how close is it to the data?

Run:  python t3_llm_check.py
Out:  outputs/t3_llm_answers.json, outputs/t3_comparison.csv, outputs/t3_metrics.txt

TODO(team): needs GROQ_API_KEY + GEMINI_API_KEY; write the trust conclusion in the report. See TODO.md #5.
"""
import json

import pandas as pd
from tqdm import tqdm

from common import MAIN_LLM, OUT, SECOND_LLM, llm, parse_json_reply
from t2_outlook import load_monthly

SYSTEM = ("You are asked about police incident reports in New York City, by NYPD police precinct. "
          "Answer with JSON only, no prose, in exactly this form: "
          '{"neighbourhoods": [{"name": "<name exactly as given>", "rating": <integer 1-5>, '
          '"incidents_per_month": <number>}]}. Rating 1 = fewest reported incidents, 5 = most. '
          "Include every neighbourhood given, once each, and no others.")


def real_averages():
    return load_monthly().groupby("neighbourhood").incidents.mean().round(1)


def validate(obj, names):
    """Keep only well-formed entries. Returns (dict name -> (rating, estimate), invented names)."""
    if not isinstance(obj, dict) or not isinstance(obj.get("neighbourhoods"), list):
        raise ValueError("top level must be {'neighbourhoods': [...]}")
    good, invented = {}, []
    for e in obj["neighbourhoods"]:
        if not isinstance(e, dict):
            continue
        name, rating, est = e.get("name"), e.get("rating"), e.get("incidents_per_month")
        if name not in names:
            invented.append(str(name))
            continue
        if isinstance(rating, bool) or not isinstance(rating, (int, float)) or rating != int(rating) or not 1 <= rating <= 5:
            continue
        if isinstance(est, bool) or not isinstance(est, (int, float)) or est < 0:
            continue
        good.setdefault(name, (int(rating), float(est)))
    return good, invented


def ask(provider, names, real, with_data):
    user = "Neighbourhoods:\n" + "\n".join(names)
    if with_data:
        user += ("\n\nReal average reported incidents per month, 2022-2024 (CSV):\n"
                 + real.rename("avg_incidents_per_month").to_csv())
    note = ""
    for _ in range(2):  # one retry if the JSON does not validate
        reply = llm(SYSTEM, user + note, provider=provider)
        try:
            good, invented = validate(parse_json_reply(reply), set(names))
            return reply, good, invented
        except ValueError as e:  # json.JSONDecodeError is a ValueError
            note = f"\n\nYour previous reply was invalid ({e}). Reply with the JSON only."
    return reply, {}, []


def metrics(good, invented, real):
    df = pd.DataFrame([(n, r, e) for n, (r, e) in good.items()], columns=["neighbourhood", "rating", "estimate"])
    df["real"] = df.neighbourhood.map(real)
    real_top5 = set(real.nlargest(5).index)
    llm_top5 = set(df.sort_values(["rating", "estimate"], ascending=False).head(5).neighbourhood)
    ape = (100 * (df.estimate - df.real).abs() / df.real).median()
    # TODO(team): replace pandas' built-in .corr(method="spearman") below with your own Spearman
    # (rank both columns, then Pearson on the ranks) to meet "write your own code for every check". See TODO.md #5b.
    return {"answered": len(df), "spearman_rating_vs_real": round(df.rating.corr(df.real, method="spearman"), 3),
            "top5_overlap": len(real_top5 & llm_top5), "median_pct_error": round(ape, 1),
            "skipped": sorted(set(real.index) - set(df.neighbourhood)), "invented": invented}


def main():
    real = real_averages()
    names = list(real.index)
    answers, comp, lines = {}, pd.DataFrame({"real_avg_per_month": real}), []
    runs = [(p, w) for p in (MAIN_LLM, SECOND_LLM) for w in (False, True)]
    for provider, with_data in tqdm(runs, desc="Asking LLMs", unit=" run"):
        run = f"{provider}_{'with' if with_data else 'without'}_data"
        reply, good, invented = ask(provider, names, real, with_data)
        answers[run] = {"raw_reply": reply, "parsed": {n: {"rating": r, "incidents_per_month": e} for n, (r, e) in good.items()}}
        comp[f"{run}_rating"] = pd.Series({n: r for n, (r, _) in good.items()})
        comp[f"{run}_estimate"] = pd.Series({n: e for n, (_, e) in good.items()})
        m = metrics(good, invented, real) if good else {"answered": 0}
        lines.append(f"{run}: " + json.dumps(m))
        tqdm.write(lines[-1])
    (OUT / "t3_llm_answers.json").write_text(json.dumps(answers, indent=2), encoding="utf-8")
    comp.rename_axis("neighbourhood").to_csv(OUT / "t3_comparison.csv")
    (OUT / "t3_metrics.txt").write_text(
        "Task 3 metrics (real = Task 1 average reported incidents per month, 2022-2024)\n"
        "spearman: rank correlation of LLM rating vs real average; top5_overlap: real top-5 also in LLM top-5;\n"
        "median_pct_error: median |estimate - real| / real * 100. LLM numbers are LLM estimates.\n\n"
        + "\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
