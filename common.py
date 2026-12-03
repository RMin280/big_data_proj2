"""Shared helpers used by every task: cached API calls, LLM calls, the number check and geometry.

TODO(team): every function body below is yours to write (ground rule: "write your own code for every
API call, every data transformation, every prompt and every check"). See TODO.md section A.
"""
import os
from pathlib import Path

ROOT = Path(__file__).parent
CACHE = ROOT / "cache"
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)

CITY = "New York"
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]

# Chat endpoints from Appendix A (Groq, OpenRouter and Ollama share one request format).
PROVIDERS = {
    "groq": ("https://api.groq.com/openai/v1/chat/completions", "GROQ_API_KEY", "openai/gpt-oss-120b"),
    "openrouter": ("https://openrouter.ai/api/v1/chat/completions", "OPENROUTER_API_KEY", None),
    "ollama": ("http://localhost:11434/v1/chat/completions", None, "llama3.2"),
    # TODO(team): Gemini (second model for Task 3) - use google-genai or plain HTTP, see TODO.md A2.
}
MAIN_LLM = os.environ.get("MAIN_LLM", "groq")
SECOND_LLM = os.environ.get("SECOND_LLM", "gemini")

API_CALLS = {"count": 0}  # Task 7 reads this: increment it on every real network call (not cache hits)


def load_env():
    """Read KEY=VALUE lines from .env into os.environ so keys never live in the code."""
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


load_env()


def cached_request(service, method, url, params=None, body=None, headers=None, refresh=False):
    """Call an API once, save the response under cache/<service>/ with the time received, reuse it after.

    Returns (response_json, retrieved_at, from_cache). Wait >= 1 s between calls to the same host.
    TODO(team): write this. See TODO.md A1.
    """
    raise NotImplementedError


def age_label(retrieved_at):
    """'35 min old' / '3 h old' / '2 days old' for a cached response. TODO(team): TODO.md A1."""
    raise NotImplementedError


def llm(system, user, provider=None):
    """One chat call (system + user message, temperature 0); returns the reply text. TODO(team): TODO.md A2."""
    raise NotImplementedError


def parse_json_reply(text):
    """Pull the JSON object out of an LLM reply (it may add prose around it). TODO(team): TODO.md A2."""
    raise NotImplementedError


def number_check(summary, source_text):
    """Return the numbers in summary that do NOT appear in source_text (empty list = pass). TODO(team): TODO.md A3."""
    raise NotImplementedError


def grounded_summary(system, payload_text, attempts=3):
    """Ask the main LLM to summarise payload_text; retry while number_check fails.

    Returns (summary or None, offending numbers). TODO(team): TODO.md A3.
    """
    raise NotImplementedError


def haversine_km(lat1, lon1, lat2, lon2):
    """Great-circle distance in km. TODO(team): TODO.md A4."""
    raise NotImplementedError


def point_in_polygon(lon, lat, geometry):
    """Ray-casting test for a GeoJSON Polygon/MultiPolygon (respect holes). TODO(team): TODO.md A4."""
    raise NotImplementedError


def load_precincts():
    """NYPD precinct boundaries (Socrata dataset y76i-bdw7, GeoJSON) as [(name, geometry), ...].

    TODO(team): TODO.md A4.
    """
    raise NotImplementedError


def neighbourhood_of(lat, lon, precincts):
    """Name of the precinct containing the point, or None. TODO(team): TODO.md A4."""
    raise NotImplementedError


def month_number(m):
    """'July', 'jul', '7' or 7 -> 7. TODO(team): TODO.md A5."""
    raise NotImplementedError
