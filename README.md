# SafeStay — New York City (CS4371 Group Project 2, Group 40)

LLM-assisted trip planner for New York City built on NYPD complaint data (Spark), Xotelo hotel prices,
Homework 2/4 temperatures, OpenStreetMap attractions and `openai/gpt-oss-120b` on Groq.
Neighbourhoods are NYPD police precincts (`addr_pct_cd`).

> **Status:** skeleton. The API calls, data transformations, prompts and checks are still `TODO(team)`
> stubs, which the team writes itself (ground rule). See [TODO.md](TODO.md).

## Install

1. Python 3.10+ and **Java 17** (needed by Spark). On Windows also set up `winutils.exe` and `HADOOP_HOME`
   (or run Task 1 in WSL), otherwise Spark cannot write Parquet.
2. `pip install -r requirements.txt`

## Environment variables

Copy `.env.example` to `.env` and fill it in (it is git-ignored; never commit keys):

| Variable | Where to get it | Used by |
|---|---|---|
| `GROQ_API_KEY` | console.groq.com (free) | Tasks 2, 3, 5, 7, 8 |
| `GEMINI_API_KEY` | Google AI Studio (free) | Task 3 second model |
| `SOCRATA_APP_TOKEN` | data.cityofnewyork.us → Developer Settings (free) | Task 1 download |
| `MAIN_LLM=openrouter` + `OPENROUTER_API_KEY` | openrouter.ai | only if Groq is down |
| `SECOND_LLM=ollama` | local Ollama (`ollama pull llama3.2`) | instead of Gemini |

## Run (in this order)

```
python selftest.py                       # your offline checks (TODO.md A6)
python t1_pipeline.py                    # download 2022-2024 (cached) + Spark clean/summarise
python t2_outlook.py July December
python t3_llm_check.py
python t4_hotels.py --check-in 2027-07-10 --nights 3 --guests 2 --budget 250
python t6_best_month.py
python t8_places.py July December --budget 250
streamlit run app.py                     # Task 5 web app at http://localhost:8501
python t7_eval.py
```

All outputs go to `outputs/`. Every API response is saved in `cache/<service>/` with the time it was
received and reused on the next run (1 s gap between calls to the same host). Delete a file there, or use
`--refresh` (Task 4) / the "Fetch live hotel prices" box in the app, to call again.

## Files

| File | Task |
|---|---|
| `common.py` | cached HTTP, LLM call, number check, haversine, ray-casting point-in-polygon |
| `t1_pipeline.py` | 1 – ingest + Spark cleaning, category mapping, neighbourhood × month summary |
| `t2_outlook.py` | 2 – monthly outlook + grounded LLM summary |
| `t3_llm_check.py` | 3 – LLM claims vs data (Groq + Gemini, with and without data) |
| `t4_hotels.py` | 4 – hotels, prices by site, cheapest, nearby, cached fallback |
| `assistant.py`, `app.py` | 5 – request extraction, follow-ups, grounded answers, Streamlit app |
| `t6_best_month.py` | 6 – best month (scoring rule in the docstring) |
| `t7_eval.py` | 7 – evaluation on 20+ hand-labelled requests |
| `t8_places.py` | 8 – OSM attractions, best places/neighbourhoods (scoring rules in the docstring) |

Data: NYPD Complaint Data Historic (`qgea-i56i`), NYPD precincts (`y76i-bdw7`), Xotelo, OpenStreetMap
(© OpenStreetMap contributors, ODbL). Demographic fields must never be downloaded. The system must only search and
compare prices, never book.
