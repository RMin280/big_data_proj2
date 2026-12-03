# TODO — what is left for the team (Group 40, New York)

Deadline: **5 December 2026, 11:59 pm.** The code for Tasks 1–8 is written. What's left either needs
your accounts and API keys, a Java install, things only your team can write or decide, or the live demo.
Do them in this order, because each task uses the outputs of the earlier ones.

**Already done:** `selftest.py` passes. Using the real APIs, the Xotelo hotel list (100 hotels), the precinct
lookup for those hotels, live rates for 3 hotels, and the Overpass download (2,459 attractions) all worked.
Those responses are saved in `cache/`. Nothing that needs an API key or Spark has been run yet.

---

## 1. Install Java + Python packages
**Files:** none (environment) · **Needed by:** `t1_pipeline.py`
- Install **Java 17** (e.g. Eclipse Temurin 17) and make sure `java -version` works in a new terminal.
- Windows only: Spark needs `winutils.exe` to write Parquet. Download `winutils.exe` + `hadoop.dll` for
  Hadoop 3.3 (only from a source you trust), put them in `C:\hadoop\bin`, and set `HADOOP_HOME=C:\hadoop`
  and add `%HADOOP_HOME%\bin` to `PATH`. Or skip this and run Task 1 in WSL/Linux.
- `pip install -r requirements.txt`

## 2. Create free accounts and fill in `.env`
**Files:** `.env` (create from `.env.example`, never commit it) · **Read by:** `common.py`
- `GROQ_API_KEY` from console.groq.com
- `GEMINI_API_KEY` from Google AI Studio. Or install Ollama, run `ollama pull llama3.2`, and set `SECOND_LLM=ollama`.
- `SOCRATA_APP_TOKEN` from data.cityofnewyork.us (sign in → Developer Settings → Create App Token)
- Don't give a credit card to any of these. A real key found in the repo costs 10 marks: check with
  `git status` before every commit that `.env` isn't listed.

## 3. Run Task 1 (Spark pipeline)
**File:** `t1_pipeline.py` → `outputs/neighbourhood_month.parquet`, `outputs/t1_summary.txt`
- `python t1_pipeline.py`. Downloads about 1.66M rows in 34 pages of 50,000 into `cache/socrata_nypd/`.
  This folder is several hundred MB and is git-ignored. Don't put it in the ZIP.
- Check `t1_summary.txt`: row counts for each cleaning step, about 77 precincts, and dates from 2022-01-01 to 2024-12-31.
- Check the category mapping at the bottom of `t1_summary.txt`. If you disagree with an offence's category,
  edit the `PERSONS`/`PROPERTY` lists in `t1_pipeline.py`. Then copy the final mapping into the report.
- If Spark runs out of memory, raise `spark.driver.memory` in `t1_pipeline.py`.

## 4. Run Task 2
**File:** `t2_outlook.py` → `outputs/t2_outlook_july.csv`, `t2_outlook_december.csv`, `t2_summary_*.md`
- `python t2_outlook.py July December`. Read both summaries. If one says "failed the number check", look
  at which numbers were rejected and adjust the `SYSTEM` prompt if needed.

## 5. Run Task 3 and write its conclusion
**File:** `t3_llm_check.py` → `outputs/t3_llm_answers.json`, `t3_comparison.csv`, `t3_metrics.txt`
- `python t3_llm_check.py` (4 LLM calls: Groq and Gemini, each with and without data).
- **Report:** say plainly whether an LLM alone could be trusted for this, using the Spearman, top-5 overlap,
  median % error and skipped/invented numbers. Explain why the system uses the data and not the LLM's memory.
- If Groq was down and you used OpenRouter, say so in the report.

## 5b. Hand-write the Spearman correlation (Task 3)
**File:** `t3_llm_check.py`, function `metrics()` (look for the `TODO(team)` comment)
- **Context:** Ground rule "Build it from scratch" says *"Write your own code for every API call, every
  data transformation, every prompt and every check."* Task 3 currently gets the Spearman rank correlation
  between the LLM rating and the real monthly average from pandas' built-in
  `df.rating.corr(df.real, method="spearman")`. That's probably allowed, since pandas is an allowed library,
  but a strict reading of "every check" means writing it yourselves. It's only a few lines, so it's
  cheap insurance.
- **How:** rank both columns, giving ties the average rank (`series.rank()` does this by default, or write
  your own ranking). Then compute the Pearson correlation of the two rank lists:
  `r = sum((x - mx) * (y - my)) / sqrt(sum((x - mx)**2) * sum((y - my)**2))`.
  The shortcut `1 - 6*sum(d²)/(n(n²-1))` is only exact when there are no ties. The 1–5 LLM ratings have
  many ties, so use the Pearson-on-ranks form.
- **Check:** compare against pandas on a small example (the two should agree), and add an `assert` to
  `selftest.py`. Run `python t3_llm_check.py` again afterwards.
- Do this **before** step 5's final run, so `t3_metrics.txt` comes from your own code.

## 6. Run Task 4
**File:** `t4_hotels.py` → `outputs/t4_hotels.csv`, `outputs/t4_nearby.csv`
- `python t4_hotels.py --check-in 2027-07-10 --nights 3 --guests 2 --budget 250`. Prices 100 hotels
  (about 2 minutes on the first run, then cached). Choose any future check-in date that's within about 11 months.
- Tasks 5 and 8 use this `t4_hotels.csv`, so rerun Task 8 after you change it.
- Optional, skipped on purpose: the SerpApi backup. When Xotelo is down, the code already falls back to
  cached prices labelled with their age, which is what the spec requires.

## 7. Run Task 6
**File:** `t6_best_month.py` → `outputs/t6_best_months.csv`
- `python t6_best_month.py`. The scoring rule and its justification are in the file's docstring.
  Copy them into the report (and change the weights if your team disagrees).

## 8. Run Task 8
**File:** `t8_places.py` → `outputs/t8_attractions_<month>.csv`, `t8_neighbourhoods_<month>.csv`, `t8_summary_<month>.md`
- `python t8_places.py July December --budget 250`. The scoring rules are in the docstring. Copy them into the report.

## 9. Use the web app and record transcripts
**Files:** `app.py` → write `outputs/t5_transcripts.md` yourselves
- `streamlit run app.py` and test both tabs (Chat and Map).
- Have **at least five complete conversations**, including one with a missing field (e.g. "Book me something
  nice in New York.", then answer the follow-up) and one out-of-scope request ("What's the safest hotel in Miami?").
  After each one, click **Download transcript** in the sidebar, then **New conversation**. Paste all of them
  into `outputs/t5_transcripts.md`.

## 10. Task 7 evaluation
**File:** `t7_eval.py` → `outputs/t7_evaluation.csv`
- **Redo the Task 7 labels by hand.** The spec says the correct JSON fields must be "written down by hand
  before you run them". Claude drafted the 22 labels in `TESTS`, so that doesn't count. Write each label
  yourselves: intents, city, check_in, nights, guests, max_price_per_night, month, and the expected
  behaviour (answer/ask/decline). Then replace the drafted values in `TESTS`. Adding a few requests of your
  own helps. Only after that, run `python t7_eval.py`. Mention in the AI appendix that you rewrote them.
- Note: `TODAY` is fixed at 2026-12-02 so that relative dates have a single correct answer.
- **Report:** a results table (field accuracy, behaviour accuracy, ask/decline accuracy, number-check pass
  rate, time and API calls per request) and a short failure analysis using the `wrong_fields` column.
  API calls show 0 for cached runs. Run once with an empty `cache/llm_groq` if you want real call counts.

## 11. Write the report (PDF, 10–15 pages + AI appendix)
**File:** new, e.g. `report/Group40-NewYork-report.pdf`
- Architecture diagram, data sources with retrieval dates (see `retrieved_at` in the `cache/` files) and
  data cleaning (6 marks).
- Spark pipeline, row counts, category mapping (6).
- Each prompt (`SYSTEM`/`EXTRACT_SYSTEM`/`ANSWER_SYSTEM` in the code), the JSON validation, the number check
  (`common.number_check`), and the Task 3 conclusion (6).
- Results of Tasks 2–8, the Task 6 and Task 8 scoring rules, and the Task 7 table + failure analysis (8).
- Limitations and a **contribution table** (who did what) (4).
- **Responsible use (10):** reported incidents ≠ risk to a visitor; how ranking neighbourhoods can stigmatise
  residents; what Task 3 showed about LLM facts; the terms of use of Socrata/NYC Open Data, Xotelo, Overpass/OSM
  (ODbL), Groq and Gemini.

## 12. AI use disclosure (required)
**Folder:** `ai_transcripts/` in the ZIP
- This code was drafted with **Claude Code (Claude)**. Export this whole conversation to PDF (Ctrl+P → Save as
  PDF), check that long code blocks are complete, and save it as `ai_transcripts/<Member>-Claude-01.pdf`.
  Do the same for every other AI chat any member used.
- In the report's AI appendix, list each tool, the member who used it, which tasks and files it was used for,
  and what you checked or changed yourselves.
- Every member must be able to explain every file at the demo, so read through them together.

## 13. Live demo (20 marks, required: if you miss it the whole project gets 0)
- Sign up for a slot on the demo sign-up sheet.
- Before the demo: clone the submitted code into a fresh folder, copy in `cache/` and `.env`, and run the
  scripted steps: Task 2 for a month the TAs name; Task 4 live and then cached (tick/untick "Fetch live hotel prices";
  the app prices 20 hotels, `APP_HOTEL_LIMIT` in `assistant.py`); nearby alternatives; Task 6 + one Task 3
  comparison; and Task 8 on the Map tab.
- For the overview, prepare an architecture diagram and a few numbers about the data.

## 14. Submit the ZIP
**File:** `Group40-NewYork-GP2.zip` (check the exact group format with your instructor; the example in the spec is `Group07-Chicago-GP2.zip`)
- Include the source, README, `cache/` **without** `cache/socrata_nypd/` (it has to stay under 200 MB, otherwise
  give a link), all `outputs/` files, the report PDF and `ai_transcripts/`.
- Leave out `.env`, `data/raw_incidents.parquet/` and `cache/socrata_nypd/` (the full raw incident data isn't allowed).
