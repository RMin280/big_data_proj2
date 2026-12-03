"""Task 5 web app. Run:  streamlit run app.py

TODO(team): record 5+ conversations into outputs/t5_transcripts.md (sidebar "Download transcript"). See TODO.md #9.
"""
import pandas as pd
import streamlit as st

from assistant import respond
from common import MONTHS
from t8_places import SOURCE as T8_SRC, TOP10_COLS, load_hotels, rank_places

st.set_page_config(page_title="SafeStay NYC", layout="wide")
st.title("SafeStay — New York City trip planner")
OSM_CREDIT = "Map data © OpenStreetMap contributors (ODbL)."


@st.cache_data(show_spinner=False)
def places(month, budget):
    return rank_places(month, load_hotels(), budget)


@st.cache_data(show_spinner=False)
def hotels():
    return load_hotels()


def show_tables(tables):
    for title, df, source in tables:
        st.markdown(f"**{title}**")
        st.dataframe(df, hide_index=True)
        caption = f"Source: {source}"
        if "retrieved_at" in df.columns and len(df):
            caption += (f". Prices retrieved {df.retrieved_at.min()} to {df.retrieved_at.max()} UTC"
                        f" ({', '.join(sorted(set(df.price_source.astype(str))))})")
        st.caption(caption)


def transcript():
    return "\n\n".join(f"**{m['role']}:** {m['content']}" for m in st.session_state.messages)


if "messages" not in st.session_state:
    st.session_state.messages, st.session_state.details = [], {}

with st.sidebar:
    if st.button("New conversation"):
        st.session_state.messages, st.session_state.details = [], {}
    live = st.checkbox("Fetch live hotel prices (ignore cache)", help="Otherwise saved prices are reused when available.")
    st.download_button("Download transcript", transcript(), file_name="conversation.md")

chat, map_page = st.tabs(["Chat", "Map"])

with chat:
    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            show_tables(m.get("tables", []))
    if prompt := st.chat_input("e.g. 3 nights from 10 July 2027, 2 adults, under $250 a night"):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"), st.spinner("Checking data and prices..."):
            try:
                st.session_state.details, r = respond(st.session_state.details, prompt, live=live)
                text = r["text"]
                if r["passed"] is False:
                    text += "\n\n_(The written summary failed the number check, so only tables are shown.)_"
                elif r["passed"]:
                    text += "\n\n_Numbers above come from the tables below (checked in code)._"
                tables = r["tables"]
            except Exception as e:  # a service is down: say so instead of crashing the page
                text, tables = f"Sorry, a service is unavailable right now ({e}). Please try again.", []
            st.markdown(text)
            show_tables(tables)
        st.session_state.messages.append({"role": "assistant", "content": text, "tables": tables})

with map_page:
    c1, c2 = st.columns(2)
    month = c1.selectbox("Month", MONTHS, index=6)
    budget = c2.number_input("Nightly budget (USD)", min_value=50, max_value=2000, value=250, step=10)
    with st.spinner("Ranking places..."):
        a, nb = places(MONTHS.index(month) + 1, float(budget))
        h = hotels()
    pts = pd.concat([h.assign(color="#1f77b4", size=40)[["lat", "lon", "color", "size"]],
                     a.assign(color="#ff7f0e", size=25)[["lat", "lon", "color", "size"]]])
    st.map(pts, latitude="lat", longitude="lon", color="color", size="size")
    st.caption(f"Blue: hotels (Task 4, prices retrieved {h.retrieved_at.min()} to {h.retrieved_at.max()} UTC). "
               f"Orange: attractions. {OSM_CREDIT}")
    st.markdown(f"**Top 10 places to visit in {month}**")
    st.dataframe(a.head(10)[TOP10_COLS], hide_index=True)
    st.markdown(f"**Top 5 neighbourhoods (precincts) in {month}, budget ${budget}/night**")
    st.dataframe(nb.head(5), hide_index=True)
    st.caption(f"Source: {T8_SRC}. Reported incidents are not the same as risk to a visitor.")
