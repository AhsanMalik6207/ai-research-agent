import streamlit as st

from agent import DEPTHS, research

st.set_page_config(page_title="Research Desk", page_icon="🔎", layout="centered")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&family=Source+Sans+3:wght@400;600&display=swap');
html, body, .stApp p, .stApp li, input, textarea { font-family: 'Source Sans 3', sans-serif; }
h1, h2, h3 { font-family: 'Fraunces', serif !important; color: #132238; }
.hero { background: linear-gradient(120deg, #132238 55%, #2747D4); border-radius: 18px; padding: 2.2rem 2rem; margin-bottom: 1.5rem; }
.hero h1 { color: #FFFFFF !important; font-size: 2.6rem; margin: 0; padding: 0; }
.hero p { color: #D5DEF2; font-size: 1.1rem; margin: .6rem 0 0; }
.hero .mark { width: 72px; height: 8px; background: #FFD84D; margin-top: 1.1rem; }
.stButton button, .stDownloadButton button, .stFormSubmitButton button { border-radius: 10px; font-weight: 600; }
[data-testid="stForm"] { background: #FFFFFF; border: 1px solid #D5DEF2; border-radius: 14px; }
</style>
<div class="hero">
  <h1>Research Desk</h1>
  <p>Give me a topic. I search the web and write you a report with sources.</p>
  <div class="mark"></div>
</div>
""", unsafe_allow_html=True)


def secret_key() -> str:
    try:
        return st.secrets["GEMINI_API_KEY"]
    except (KeyError, FileNotFoundError):
        return ""


# Same topic within 6 hours is served from memory, which saves free quota.
@st.cache_data(ttl=6 * 3600, max_entries=200, show_spinner=False)
def cached_research(topic: str, depth: str, _api_key: str):
    return research(topic, depth, _api_key)


st.session_state.setdefault("history", [])

with st.sidebar:
    st.header("Settings")
    own_key = st.text_input("Your Gemini API key (optional)", type="password",
                            help="Use your own free key if the shared one is busy.")
    st.link_button("Get a free key", "https://aistudio.google.com/apikey")
    st.header("Your reports")
    if not st.session_state.history:
        st.caption("Reports from this visit appear here.")
    for i, item in enumerate(st.session_state.history):
        if st.button(item["topic"][:40], key=f"history_{i}", width="stretch"):
            st.session_state.current = item

EXAMPLES = ["AI in healthcare", "Solar energy in Pakistan", "Future of remote work"]


def use_example():
    if st.session_state.example:
        st.session_state.topic = st.session_state.example


st.pills("Try an example", EXAMPLES, key="example", on_change=use_example)

with st.form("research_form"):
    topic = st.text_area("Research topic", key="topic", max_chars=300,
                         placeholder="For example: How is AI changing farming?")
    depth = st.radio("Report length", list(DEPTHS), index=1, horizontal=True)
    submitted = st.form_submit_button("Write report", type="primary",
                                      width="stretch")

if submitted:
    api_key = own_key.strip() or secret_key()
    if not topic.strip():
        st.warning("Type a topic first.")
    elif not api_key:
        st.error("No API key found. Paste your Gemini key in the sidebar.")
    else:
        try:
            with st.status("Researching and writing. This can take a few minutes.") as status:
                report, sources, model = cached_research(topic.strip(), depth, api_key)
                status.update(label="Report ready", state="complete")
            item = {"topic": topic.strip(), "report": report,
                    "sources": sources, "model": model}
            st.session_state.current = item
            st.session_state.history.insert(0, item)
            st.session_state.history = st.session_state.history[:10]
        except Exception as error:
            status.update(label="Could not finish", state="error")
            print(error)  # full detail goes to the Streamlit Cloud logs
            st.error("The report could not be written. The reason is shown below.")
            st.code(str(error).replace(api_key, "***")[:1500], language=None, wrap_lines=True)

current = st.session_state.get("current")
if current:
    st.divider()
    report_tab, source_tab = st.tabs(["Report", f"Sources ({len(current['sources'])})"])
    with report_tab:
        with st.container(border=True):
            st.markdown(current["report"])
        st.caption(f"Written by {current['model']}. AI can be wrong, so check important facts.")
        st.download_button("Download report", current["report"],
                           file_name="research_report.md", mime="text/markdown")
    with source_tab:
        st.caption("All pages the search found. Links cited in the report come from these.")
        for url, title in current["sources"].items():
            st.markdown(f"- [{title}]({url})")
