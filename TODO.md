# TODO — what is left for the team (Group 40, New York)

Deadline: **5 December 2026, 11:59 pm.**

The ground rule *"Write your own code for every API call, every data transformation, every prompt and
every check"* means your team must write that code. So the repo is now a **skeleton**: each file has its
functions named, with a docstring saying what the function must do and `raise NotImplementedError`.
Search for `TODO(team)` to find them all.

**What's still in the repo:**
- File layout and function names
- The spec's URLs and keys
- `.env` loading
- `app.py` (Streamlit page layout only)
- README, `.env.example`, `requirements.txt`, `data/city_temperature.csv`

**What was removed:**
- All API-call, transformation, prompt and check code
- `selftest.py`
- The `cache/` responses fetched while testing (your own code should fetch and save its own)

The removed code is still in git history (commits `8520e3e`..`cc1989c`) and in this Claude conversation.
**Both have to be disclosed (see D2).** Don't copy that code back in: write your own.

Sections: **0** setup → **A** shared helpers (`common.py`) → **B** tasks in order → **C** run → **D** report,
disclosure, demo, ZIP. Facts below marked *(checked)* were confirmed against the live APIs on 2026-12-02.

---

## 0. Setup

### 0.1 Java + packages
- Install **Java 17** (e.g. Eclipse Temurin from adoptium.net). Check that `java -version` works in a new terminal.
- **Windows only:** Spark needs `winutils.exe` + `hadoop.dll` to write Parquet. Apache doesn't publish these.
  The usual community source is https://github.com/cdarlint/winutils (folder `hadoop-3.3.5/bin` or `hadoop-3.3.6/bin`).
  1. Put both files in `C:\hadoop\bin`.
  2. Set the user variable `HADOOP_HOME=C:\hadoop` and add `C:\hadoop\bin` to `Path`.
  3. Open a new terminal and check that `winutils.exe ls C:\` prints a listing.
  4. If you get an `UnsatisfiedLinkError`, also copy `hadoop.dll` to `C:\Windows\System32`.
  Or skip all of this and run Task 1 in WSL (`wsl --install`).
- `pip install -r requirements.txt`. tqdm isn't on the spec's library list. It only shows progress, but
  mention it in the report, or drop it.

### 0.2 Free accounts → `.env`
Copy `.env.example` to `.env` (git-ignored). A key found in the repo costs 10 marks: check `git status` before every commit.
- `GROQ_API_KEY`: console.groq.com
- `GEMINI_API_KEY`: Google AI Studio. Or install Ollama, run `ollama pull llama3.2`, and set `SECOND_LLM=ollama`.
- `SOCRATA_APP_TOKEN`: data.cityofnewyork.us → sign in → Developer Settings → Create App Token.
- Never enter a credit card.

---

## A. Shared helpers — `common.py`

### A1. `cached_request()` and `age_label()`
- Use `requests`. Build the cache key from method + URL + params + body (hash it, e.g. `hashlib.sha1`),
  **never** from headers, because they hold your keys.
- Save `{"retrieved_at": <UTC ISO time>, "request": ..., "response": <json>}` to `cache/<service>/<hash>.json`.
  Return the saved copy unless `refresh=True`.
- Keep the time of the last call per host and sleep so calls to the same host are at least 1 s apart.
- Increment `API_CALLS["count"]` on each real network call. Task 7 reports this number.
- Retry on HTTP 429/502/503/504 with growing waits (2 s, 4 s, 8 s). Overpass often answers 502/504 "server
  at capacity" *(checked)*. If it still fails, raise an error the caller can catch, because Task 4 must fall back to the cache.
- Always send a `User-Agent` header naming your program. Overpass asks for one.
- `age_label`: the gap between now and `retrieved_at`, written as minutes, hours or days.

### A2. `llm()` and `parse_json_reply()`
- POST to the provider's chat endpoint (`PROVIDERS`) with header `Authorization: Bearer <key>` and body
  `{"model", "temperature": 0, "messages": [{"role": "system", ...}, {"role": "user", ...}]}`.
  The reply text is in `["choices"][0]["message"]["content"]`. Cache it with `cached_request` too.
- **Gemini:** use the `google-genai` package as Appendix A says, or Gemini's OpenAI-compatible endpoint
  `https://generativelanguage.googleapis.com/v1beta/openai/chat/completions` (model e.g. `gemini-2.5-flash`).
  If you use the endpoint, say in the report that you used plain HTTP. Add your choice to `PROVIDERS`.
- If Groq is down, use OpenRouter (pick a `:free` model) and **say so in the report**.
- `parse_json_reply`: models sometimes wrap the JSON in prose or code fences, so cut out the `{ ... }` part before `json.loads`.

### A3. `number_check()` and `grounded_summary()`
- Pull every number out of the summary and out of the text you sent. A summary number passes if it equals
  a source number.
- Pitfalls found while testing:
  - CSV commas: `Precinct 14,812.3` is **two** numbers (14 and 812.3), but `1,000` in prose is one.
    Parse the source both ways.
  - Don't treat `-` as a minus sign: `2022-2024` is two years.
  - Allow a share written as a percent (0.123 → 12.3).
  - Put any number the LLM may repeat (the month, "5 neighbourhoods", the user's budget) into the text you send.
- `grounded_summary`: call `llm`, then check. On failure, retry with a note listing the bad numbers.
  After 3 tries return `None`, so the caller shows the table only.

### A4. Geometry: `haversine_km()`, `point_in_polygon()`, `load_precincts()`, `neighbourhood_of()`
- **Haversine:** Earth radius 6371 km. Times Square to the Empire State Building is about 1.1 km, a handy test.
- **Ray casting:** cast a ray east from the point and count edge crossings; an odd count means inside.
  GeoJSON coordinates are **[lon, lat]**.
  - A Polygon is a list of rings: the first is the outline, the rest are holes, and a point in a hole is outside.
  - A MultiPolygon is a list of Polygons.
- **Precincts:** `https://data.cityofnewyork.us/resource/y76i-bdw7.geojson?$limit=200` returns 78 features,
  each with property `precinct` (e.g. `"14"`) and a MultiPolygon *(checked)*. Name them like Task 1 does
  (e.g. `Precinct 14`) so the joins match.
- **Speed:** precompute each precinct's bounding box and skip polygons whose box doesn't contain the point.
  Without this, ~2,500 attractions × 78 big polygons is slow.

### A5. `month_number()`
"July", "jul", "7" and 7 all become 7.

### A6. Self-test
Write a small `selftest.py` with `assert`s for A3–A5, using hand-worked examples (a square with a hole, a
MultiPolygon, a summary that should pass and one that should fail, ties for Spearman). The spec says new
logic should leave a check.

---

## B. Tasks

### B1. Task 1 — `t1_pipeline.py` (Spark)
- **Ingest:** facts *(checked)*:
  - About **1,664,221** reports have `rpt_dt` in 2022–2024.
  - Page with `$limit=50000&$offset=...` and **always set `$order=cmplnt_num`**, otherwise pages can overlap.
  - Use `$select` to fetch only what you need: `cmplnt_num, cmplnt_fr_dt` (incident date), `rpt_dt`,
    `addr_pct_cd` (precinct), `ofns_desc, law_cat_cd, boro_nm, latitude, longitude`.
  - **Never fetch** the demographic fields `susp_*` / `vic_*` (race, sex, age group). The spec forbids using them.
  - Send the token as header `X-App-Token`.
  - Dates look like `2022-01-01T00:00:00.000`.
  - Missing values come as the **text `"(null)"`**, not JSON null.
  - Use a `$select=count(*)` query to get the total for a tqdm bar.
- **Raw Parquet:** e.g. `spark.read.option("multiLine", True).json(<cache folder>)`, then explode the response
  array, then write `data/raw_incidents.parquet`. This folder and `cache/socrata*` are git-ignored and must
  not go in the ZIP. Raise `spark.driver.memory` to around 4g.
- **Clean** (count rows after each step for `t1_summary.txt`):
  1. Turn `"(null)"` into null.
  2. Drop duplicate `cmplnt_num`.
  3. Drop rows with no incident date.
  4. Drop incident dates outside 2022–2024 (some are older).
  5. Drop rows with no precinct.
  6. Drop rows with no or zero coordinates.
  7. Keep only points inside NYC, e.g. a bounding box of about lat 40.49–40.92, lon −74.27 to −73.68, or the precinct polygons.
- **Classify** `ofns_desc` into persons / property / other, and document the mapping. There are about 59
  distinct values. The biggest in 2024 *(checked)*: PETIT LARCENY, HARRASSMENT 2 (sic), ASSAULT 3 & RELATED
  OFFENSES, GRAND LARCENY, CRIMINAL MISCHIEF & RELATED OF, FELONY ASSAULT, VEHICLE AND TRAFFIC LAWS, ROBBERY,
  DANGEROUS DRUGS, BURGLARY, SEX CRIMES, FORGERY, ... Get the full list with
  `$select=ofns_desc,count(*)&$group=ofns_desc`.
- **Summarise:** one row per precinct, year and month with:
  - total incidents and the count in each category
  - the three most common offences (Window + `row_number`)
  Write `outputs/neighbourhood_month.parquet`.
- **`t1_summary.txt`:** rows before and after each step, the number of precincts (about 77), the date range,
  and the category mapping.

### B2. Task 2 — `t2_outlook.py`
- Fill months with no incidents with 0 before averaging; otherwise averages are biased upward.
- Compute these per precinct:
  - **level** = mean of the chosen month over 3 years
  - **share** = level / city total for that month
  - **seasonal ratio** = level / mean of all 36 months
  - the persons/property split
- Build the 15 rows (5 most incidents, 5 largest seasonal increase, 5 fewest) and send them as CSV in the
  **user** message. Write your own system prompt: only use these numbers, say "reported incidents", keep it short.
- Run the number check. If it fails, write the table only. Do this for at least 2 months.

### B3. Task 3 — `t3_llm_check.py`
- Write your own prompt asking for JSON only, e.g.
  `{"neighbourhoods": [{"name", "rating" 1-5, "incidents_per_month"}]}` for the precinct list.
- **Validate in code:**
  - the right shape
  - names from your list (record invented ones)
  - an integer rating from 1 to 5
  - a non-negative number for the estimate
  - which precincts were skipped
  Retry once on invalid JSON.
- Four runs: Groq and the second model, each without data and with your Task 1 monthly averages as CSV.
- **Metrics:**
  - **Spearman** of rating vs the real average. Write it yourself: rank both lists, giving **tied values the
    average rank** (the 1–5 ratings have many ties), then take the Pearson correlation of the ranks. Don't use
    `1 − 6Σd²/(n(n²−1))`, which is only exact without ties.
  - top-5 overlap (break rating ties by the estimate)
  - median of |estimate − real| / real × 100
  - skipped and invented precincts
- **Report:** say plainly whether an LLM alone can be trusted for this, and why the system uses the data instead.

### B4. Task 4 — `t4_hotels.py`
- **Hotel list:** `https://data.xotelo.com/api/list?location_key=g60763&offset=0&limit=100&sort=best_value`
  *(checked)* returns `result.list[]` with `name`, `key` (e.g. `g60763-d1938661`) and `geo.latitude/longitude`.
  `total_count` is about 1,051 and `limit=100` works.
- **Rates:** `https://data.xotelo.com/api/rates?hotel_key=...&chk_in=YYYY-MM-DD&chk_out=...&adults=2`
  *(checked)* returns `result.rates[]` with `{code, name ("Booking.com", "Agoda.com", "Vio.com"...), rate, tax}`.
  The rate is in USD and looks like a nightly price, so total = rate × nights. Say this assumption in the report.
  Use check-ins in the future and within about 11 months.
- Find each hotel's precinct with your ray casting, and its cheapest site and price.
- `cheapest()`: the cheapest within budget, and the cheapest within budget **outside** the Task 2 top 5 for that month.
- `nearby()`: hotels within 2 km by your haversine, cheapest first.
- **If the API is down:** say so and use the most recent cached price for that hotel, labelled with its age
  (and its dates if they differ). Once the API has failed, stop retrying for every remaining hotel or the run
  takes minutes. Reset that at the start of the next search. SerpApi is an optional backup.
- Write `t4_hotels.csv` (price per site as columns, plus retrieval time) and `t4_nearby.csv` for 2 hotels.

### B5. Task 5 — `assistant.py` (+ `app.py`)
- **`app.py`** (Streamlit UI only) is already laid out:
  - Chat tab with `st.session_state`, a "New conversation" button and a "Download transcript" button
  - Map tab: month + budget, hotels blue / attractions orange, top 10 + top 5 tables, OSM credit
  It expects `respond()` to return the dict described in its docstring. Review it and change anything you like;
  every member must be able to explain it.
- **Extraction:** write your own prompt that turns the message plus the details so far into JSON with the
  fields `city, check_in, nights, guests, max_price_per_night, month, preferences`. Add a way to tell what the
  user wants (hotel / outlook / best month / places / out of scope).
  - Put **today's date** in the prompt so "next weekend" and "12 March" resolve to future dates.
- **Validate** every field in code: types, ranges, and a date in the future within about 11 months. Make
  invalid fields null, so you **ask instead of guessing**.
- **Follow-up:** if a required field is missing, ask for it. For example, a hotel search needs dates, nights,
  guests and budget, and the outlook/places questions need a month.
- **Decline:** another city (e.g. Miami) or an off-topic request. Treat Brooklyn, Manhattan, Queens, the Bronx,
  Staten Island and NYC as New York.
- **Answer:** run the Task 2/4/6/8 functions, send only their results as CSV/JSON to the LLM with your answer
  prompt, then run the number check. If it fails, show the tables only.
  - Show sources and price retrieval times (live/cached and their age) under every answer.
  - Keep live hotel searches to `APP_HOTEL_LIMIT` (20) so they take about a minute.
- **Output:** five or more conversations in `outputs/t5_transcripts.md` (see C).

### B6. Task 6 — `t6_best_month.py`
- `data/city_temperature.csv` has columns `Region, Country, State, City, Month, Day, Year, AvgTemperature`,
  2020–2024. `City == "New York"`. **−99 marks a missing day**, so drop those rows.
- Per month: the average temperature, `|temp − 70|`, and the average monthly city total of incidents in 2022–2024.
- Define your own scoring rule and justify it in the report, e.g. a weighted mix of normalised temperature
  distance and normalised incidents. Recommend the top 3.

### B7. Task 7 — `t7_eval.py`
- **Write the labels by hand, before running:** for each request, write the correct JSON fields and the
  expected behaviour (answer / ask / decline).
  - Adapt the Appendix B requests to New York (keep the Miami one) and add your own, for at least 20 in total.
  - Fix "today" to one date so relative dates have a single right answer.
- **Measure:**
  - field accuracy against your labels
  - how often the number check passes
  - how often a follow-up or decline is correct
  - time and API calls per request (`API_CALLS`). Cached runs show 0 calls, so clear the LLM cache once for real counts.
- **Report:** a results table and a short failure analysis.

### B8. Task 8 — `t8_places.py`
- **Overpass:** POST form field `data` to `OVERPASS_URL` with a query like
  `[out:json][timeout:180];(nwr["tourism"~"^(museum|gallery|viewpoint|zoo|aquarium|theme_park|attraction)$"]["name"](S,W,N,E);nwr["leisure"="park"]["name"](S,W,N,E););out center tags;`
  *(checked)*.
  - For the NYC bounding box this returned about **2,459** named places, about 1,660 of them parks, plus
    galleries, attractions, museums and so on.
  - Ways and areas have their coordinate in `center`; nodes have `lat`/`lon`.
  - Some parks also carry tourism tags like `camp_site`, so treat those as parks.
  - Drop places outside every precinct (the box includes New Jersey) and duplicate names.
  - `has_wikipedia` = the tags include `wikipedia` or `wikidata`.
- **For each attraction, for the chosen month:**
  - its precinct's average reported incidents (from Task 2)
  - the number of Task 4 hotels within 1 km
  - the cheapest of those hotels and its price
- **Scoring:** write and justify your own rules for:
  - places (e.g. Wikipedia article, type, hotels nearby, fewer reported incidents)
  - neighbourhoods (number of attractions, hotels in budget and their median price, reported incidents)
  Output the top 10 places and top 5 neighbourhoods.
- Fill in `TOP10_COLS`, which the app uses.
- Grounded LLM summary with your prompt and the number check, worded responsibly. Do this for at least 2 months.

---

## C. Run everything (after A and B)
```
python selftest.py
python t1_pipeline.py
python t2_outlook.py July December
python t3_llm_check.py
python t4_hotels.py --check-in 2027-07-10 --nights 3 --guests 2 --budget 250
python t6_best_month.py
python t8_places.py July December --budget 250
streamlit run app.py
python t7_eval.py
```
In the app, have five or more complete conversations, including one with a missing field and one
out-of-scope request (Miami). After each one, click **Download transcript** and then **New conversation**,
and paste them all into `outputs/t5_transcripts.md`.

---

## D. Report, disclosure, demo, submission

### D1. Report (PDF, 10–15 pages + AI appendix)
- Architecture diagram, data sources with retrieval dates (from `retrieved_at` in `cache/`) and data cleaning (6 marks).
- Spark pipeline, row counts, category mapping (6).
- Every prompt, the JSON validation, the number check, the Task 3 conclusion (6).
- Results of Tasks 2–8, the Task 6 and 8 scoring rules, and the Task 7 table + failure analysis (8).
- Limitations and a **contribution table** (4).
- **Responsible use (10):**
  - reported incidents ≠ risk to a visitor
  - how ranking neighbourhoods can stigmatise residents
  - what Task 3 showed about LLM facts
  - terms of use of NYC Open Data/Socrata, Xotelo, Overpass/OSM (ODbL), Groq and Gemini
- Mention tqdm (not on the library list) and how you called Gemini.

### D2. AI use disclosure (required)
- This repo was planned with **Claude Code**. In this session Claude first wrote a full implementation, and
  that code was then removed and turned into these TODOs (git commits `8520e3e`..`cc1989c`, plus the commit
  that removed it).
- Export the **whole** Claude conversation, first message to last, to PDF and check that the code blocks and
  tool calls are included. Save it as `ai_transcripts/<Member>-Claude-01.pdf`, and do the same for every
  other AI chat any member used.
- AI appendix: list each tool, who used it, which tasks/files it helped with (here: the skeleton, `app.py`
  layout, README, TODO.md, `.env.example`), and what you wrote, checked or changed yourselves.
  Be explicit that your team wrote the API calls, transformations, prompts and checks.
- Every member must be able to explain every file at the demo.

### D3. Live demo (20 marks, required — missing it gives 0 for the whole project)
- Sign up for a slot.
- Before the demo: clone the submitted code into a fresh folder, add `cache/` and `.env`, and run the scripted steps:
  1. Task 2 for a month the TAs name
  2. Task 4 live, then the same search from the cache
  3. nearby alternatives
  4. Task 6, plus one Task 3 comparison
  5. Task 8 on the Map tab
  Then handle two unseen chat requests, one of them missing information.
- Prepare an architecture diagram and a few numbers about the data.

### D4. Submit
- Name the archive `Group40-NewYork-GP2.zip` (the spec's example is `Group07-Chicago-GP2.zip`).
- Include:
  - source code + README
  - `cache/` **without** the raw incident pages (must be under 200 MB, otherwise give a link)
  - every `outputs/` file
  - the report PDF
  - `ai_transcripts/`
- Leave out `.env`, `data/raw_incidents.parquet/` and the raw Socrata cache.
