"""Shared helpers: cached HTTP, LLM calls, geometry and the number check."""
import hashlib
import json
import math
import os
import re
import time
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

import requests

ROOT = Path(__file__).parent
CACHE = ROOT / "cache"
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)

CITY = "New York"
BBOX = (40.49, -74.27, 40.92, -73.68)  # south, west, north, east
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
USER_AGENT = "SafeStay-CS4371-student-project"


def load_env():
    """Read KEY=VALUE lines from .env into os.environ (no extra dependency)."""
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


load_env()

# ---------------------------------------------------------------- cached HTTP
API_CALLS = {"count": 0}  # real network calls (cache hits do not count); Task 7 reads this
_last_call = {}


def _throttle(host):
    wait = 1.0 - (time.time() - _last_call.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    _last_call[host] = time.time()


def _cache_path(service, key_obj):
    h = hashlib.sha1(json.dumps(key_obj, sort_keys=True).encode()).hexdigest()[:20]
    return CACHE / service / f"{h}.json"


def cached_request(service, method, url, params=None, body=None, headers=None,
                   refresh=False, timeout=60, retries=3):
    """Return (response_json, retrieved_at_iso, from_cache).

    Every response is saved under cache/<service>/ with the time it was received and reused
    unless refresh=True. Secrets in headers are never part of the cache key or the file.
    """
    key = {"method": method, "url": url, "params": params, "body": body}
    path = _cache_path(service, key)
    if path.exists() and not refresh:
        saved = json.loads(path.read_text(encoding="utf-8"))
        return saved["response"], saved["retrieved_at"], True

    host = urlparse(url).netloc
    last_err = None
    for attempt in range(retries):
        _throttle(host)
        try:
            API_CALLS["count"] += 1
            as_form = isinstance(body, dict) and service == "overpass"
            r = requests.request(method, url, params=params, data=body if as_form else None,
                                 json=None if as_form else body,
                                 headers={"User-Agent": USER_AGENT, **(headers or {})}, timeout=timeout)
            if r.status_code in (429, 502, 503, 504):  # busy: back off and retry
                last_err = f"HTTP {r.status_code}"
                time.sleep(2 ** (attempt + 1))
                continue
            r.raise_for_status()
            data = r.json()
            break
        except (requests.RequestException, ValueError) as e:
            last_err = str(e)
            time.sleep(2 ** (attempt + 1))
    else:
        raise RuntimeError(f"{service} unavailable: {last_err}")

    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"retrieved_at": now, "request": key, "response": data}), encoding="utf-8")
    return data, now, False


def age_label(retrieved_at):
    """'live' style label: how old a cached response is."""
    then = datetime.fromisoformat(retrieved_at)
    mins = int((datetime.now(timezone.utc) - then).total_seconds() // 60)
    if mins < 60:
        return f"{mins} min old"
    if mins < 48 * 60:
        return f"{mins // 60} h old"
    return f"{mins // 1440} days old"


# ---------------------------------------------------------------- LLMs
# Groq, OpenRouter, Ollama and Gemini all expose the same OpenAI-style chat endpoint.
PROVIDERS = {
    "groq": ("https://api.groq.com/openai/v1/chat/completions", "GROQ_API_KEY", "openai/gpt-oss-120b"),
    "openrouter": ("https://openrouter.ai/api/v1/chat/completions", "OPENROUTER_API_KEY", "openai/gpt-oss-120b:free"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "GEMINI_API_KEY", "gemini-2.5-flash"),
    "ollama": ("http://localhost:11434/v1/chat/completions", None, "llama3.2"),
}
MAIN_LLM = os.environ.get("MAIN_LLM", "groq")      # set to openrouter if Groq is down (say so in report)
SECOND_LLM = os.environ.get("SECOND_LLM", "gemini")  # or ollama


def llm(system, user, provider=None, refresh=False):
    """One chat call at temperature 0. Returns the reply text."""
    provider = provider or MAIN_LLM
    url, key_env, model = PROVIDERS[provider]
    model = os.environ.get(f"{provider.upper()}_MODEL", model)
    headers = {}
    if key_env:
        key = os.environ.get(key_env)
        if not key:
            raise RuntimeError(f"Set {key_env} in your .env file")
        headers["Authorization"] = f"Bearer {key}"
    body = {"model": model, "temperature": 0,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    data, _, _ = cached_request(f"llm_{provider}", "POST", url, body=body, headers=headers, refresh=refresh, timeout=120)
    return data["choices"][0]["message"]["content"]


def parse_json_reply(text):
    """Pull the first {...} object out of an LLM reply."""
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("no JSON object in reply")
    return json.loads(m.group(0))


# ---------------------------------------------------------------- number check
NUM_RE = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")  # 1,234.5 or 1234.5; no sign ("2022-2024")


def numbers_in(text, grouping=True):
    """Numbers in text. grouping=False reads '14,812.3' as 14 and 812.3 (CSV fields)."""
    if not grouping:
        return [float(t) for t in re.findall(r"\d+(?:\.\d+)?", text)]
    return [float(t.replace(",", "")) for t in NUM_RE.findall(text)]


def number_check(summary, source_text):
    """Every number in summary must appear in the data we sent. Returns list of offending numbers."""
    allowed = set(numbers_in(source_text)) | set(numbers_in(source_text, grouping=False))
    # A percentage written from a share (0.123 -> 12.3%) is the same number, so allow that form too.
    allowed |= {round(a * 100, 1) for a in allowed} | {round(a * 100) for a in allowed}
    bad = []
    for n in numbers_in(summary):
        if not any(abs(n - a) < 1e-6 for a in allowed):
            bad.append(n)
    return bad


def grounded_summary(system, payload_text, attempts=3):
    """Ask the main LLM for a summary of payload_text; return (summary or None, last_bad_numbers)."""
    bad = []
    for i in range(attempts):
        extra = "" if not bad else f"\nYour previous answer used numbers not in the data: {bad}. Use only numbers that appear in the data."
        reply = llm(system, payload_text + extra)
        bad = number_check(reply, payload_text)
        if not bad:
            return reply, []
    return None, bad


# ---------------------------------------------------------------- geometry
def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def point_in_ring(lon, lat, ring):
    """Ray casting: count edge crossings of a ray going east from the point."""
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def point_in_polygon(lon, lat, geometry):
    """GeoJSON Polygon/MultiPolygon; first ring is the outline, the rest are holes."""
    polys = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
    for poly in polys:
        if point_in_ring(lon, lat, poly[0]) and not any(point_in_ring(lon, lat, h) for h in poly[1:]):
            return True
    return False


@lru_cache(maxsize=1)
def load_precincts():
    """NYPD precinct boundaries (dataset y76i-bdw7) as a list of (name, geometry, bbox)."""
    data, _, _ = cached_request("boundaries", "GET", "https://data.cityofnewyork.us/resource/y76i-bdw7.geojson",
                                params={"$limit": 200})
    out = []
    for f in data["features"]:
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        pts = [p for poly in polys for p in poly[0]]  # outer rings
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        out.append((precinct_name(f["properties"]["precinct"]), f["geometry"], (min(xs), min(ys), max(xs), max(ys))))
    return out


def precinct_name(code):
    return f"Precinct {int(float(code))}"


def neighbourhood_of(lat, lon, precincts):
    for name, geom, (x0, y0, x1, y1) in precincts:
        if x0 <= lon <= x1 and y0 <= lat <= y1 and point_in_polygon(lon, lat, geom):
            return name
    return None


def month_number(m):
    """'July', 'jul', '7' or 7 -> 7."""
    if isinstance(m, int) or str(m).isdigit():
        return int(m)
    for i, name in enumerate(MONTHS, 1):
        if name.lower().startswith(str(m).strip().lower()[:3]):
            return i
    raise ValueError(f"unknown month {m!r}")
