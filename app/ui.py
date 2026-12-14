
import json
import os
import uuid
from datetime import datetime
from pathlib import Path

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st
from langgraph.types import Command
try:
    for key in [
        "ADZUNA_APP_ID",
        "ADZUNA_APP_KEY",
        "ADZUNA_COUNTRY",
        "GOOGLE_API_KEY",
        "GOOGLE_MODEL",
    ]:
        if key in st.secrets:
            os.environ[key] = str(st.secrets[key])
except Exception:
    pass

from app.agent.graph import graph
from app.agent.state import create_initial_state
from app.schemas.request import HiringRequest
from app.agent.llm import validate_llm_config
from typing import Any, cast

from langchain_core.runnables import RunnableConfig

# --------------------------------------------------
# PAGE CONFIG
# --------------------------------------------------

st.set_page_config(
    page_title="Talent Market Scout",
    page_icon="✳",
    layout="wide",
    initial_sidebar_state="collapsed",
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_ROOT / "outputs"


# --------------------------------------------------
# STYLING
# --------------------------------------------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');

.stApp {
    background: #F6F9F6;
    color: #293D3B;
    font-family: 'DM Sans', sans-serif;
}

header, footer {visibility: hidden;}

.block-container {
    max-width: 1120px;
    padding: 1.7rem 2rem 4rem;
}

h1, h2, h3 {
    font-family: 'Manrope', sans-serif !important;
    color: #293D3B !important;
}

.brand {
    display: flex;
    align-items: center;
    gap: 10px;
    font-family: 'Manrope', sans-serif;
    font-weight: 800;
    font-size: 17px;
}

.brand-icon {
    width: 37px;
    height: 37px;
    display: flex;
    align-items: center;
    justify-content: center;
    border-radius: 13px;
    color: #347E72;
    background: linear-gradient(135deg, #DDF1D9, #C9EFEB);
    font-size: 23px;
}

.hero {
    margin-top: 28px;
    padding: 36px;
    border-radius: 25px;
    background: linear-gradient(115deg, #E1F1DF, #D7F0E9 55%, #D1EFED);
    border: 1px solid #D8EBE2;
}

.hero-kicker {
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 2px;
    color: #438679;
}

.hero-title {
    font-family: 'Manrope', sans-serif;
    font-size: clamp(30px, 4.5vw, 46px);
    font-weight: 800;
    line-height: 1.15;
    letter-spacing: -2px;
    color: #285D54;
    margin: 15px 0;
}

.hero-desc {
    font-size: 14px;
    line-height: 1.8;
    color: #587B72;
    max-width: 570px;
}

.section-kicker {
    font-size: 10px;
    color: #398D80;
    font-weight: 700;
    letter-spacing: 1.8px;
    text-transform: uppercase;
}

.section-heading {
    font-family: 'Manrope', sans-serif;
    font-size: 23px;
    font-weight: 800;
    color: #304742;
    margin-top: 5px;
}

.section-description {
    font-size: 13px;
    color: #84918C;
    margin-bottom: 18px;
}

.feature-card {
    padding: 18px;
    border-radius: 17px;
    background: white;
    border: 1px solid #E9EFEB;
    box-shadow: 0 5px 20px rgba(46,83,68,0.035);
    min-height: 100px;
}

.feature-symbol {
    font-size: 21px;
    margin-bottom: 8px;
}

.feature-name {
    font-weight: 700;
    color: #354D46;
    font-size: 13px;
}

.feature-desc {
    color: #87958E;
    font-size: 11px;
    margin-top: 4px;
}

div[data-testid="stTextInput"] label,
div[data-testid="stSelectbox"] label,
div[data-testid="stSlider"] label,
div[data-testid="stTextArea"] label,
div[data-testid="stSelectSlider"] label {
    color: #455D55;
    font-size: 12px;
    font-weight: 700;
}

.stTextInput input,
.stTextArea textarea {
    border-radius: 11px;
    border: 1px solid #C9DAD1;
    background: #FFFFFF;
    color: #293D3B !important;
    caret-color: #347E72;
}

.stTextInput input::placeholder,
.stTextArea textarea::placeholder {
    color: #71847B !important;
    opacity: 1 !important;
    -webkit-text-fill-color: #71847B !important;
}

.stTextInput input:focus,
.stTextArea textarea:focus {
    border-color: #58B9AF;
    box-shadow: 0 0 0 1px #58B9AF;
}

.stButton > button, .stFormSubmitButton > button {
    background: linear-gradient(110deg, #8BC99F, #58B9AF);
    color: #194C43;
    border: none;
    border-radius: 12px;
    font-weight: 800;
    min-height: 44px;
}

.stButton > button:hover, .stFormSubmitButton > button:hover {
    color: #194C43;
    border: none;
    filter: brightness(0.97);
}

div[data-testid="stMetric"] {
    background: white;
    border: 1px solid #E8EFEB;
    padding: 16px;
    border-radius: 15px;
}

div[data-testid="stAlert"] {
    border-radius: 12px;
}

.report-card {
    background: white;
    border: 1px solid #E8EFEB;
    border-radius: 17px;
    padding: 22px;
}

.footer {
    padding-top: 35px;
    text-align: center;
    color: #9AA9A1;
    font-size: 11px;
    letter-spacing: 1px;
}
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

defaults = {
    "stage": "form",
    "thread_config": None,
    "final_state": None,
    "interruptions": [],
    "request_input": None,
    "execution_error": None,
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


def reset_application():
    for key in defaults:
        st.session_state[key] = defaults[key]


def make_config() -> RunnableConfig:
    return {
        "configurable": {
            "thread_id": f"talent-scout-{uuid.uuid4().hex}"
        },
        "recursion_limit": 50,
    }


def get_value(obj, key, default=None):
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def save_reports(final_state):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    report_json = final_state.get("report_json")
    report_markdown = final_state.get("report_markdown")

    if not report_json or not report_markdown:
        return None, None

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    json_path = OUTPUT_DIR / f"market_report_{timestamp}.json"
    md_path = OUTPUT_DIR / f"market_report_{timestamp}.md"

    json_path.write_text(report_json, encoding="utf-8")
    md_path.write_text(report_markdown, encoding="utf-8")

    return json_path, md_path


def show_execution_result(result):
    """Store either an interruption or a completed graph result."""

    interruptions = result.get("__interrupt__", [])

    if interruptions:
        st.session_state.interruptions = interruptions
        st.session_state.stage = "clarification"
    else:
        st.session_state.final_state = result
        st.session_state.stage = "completed"


def execute_initial_request(request_data):
    """Start the existing LangGraph workflow."""

    validate_llm_config()

    request = HiringRequest(**request_data)
    initial_state = create_initial_state(request)

    config = make_config()
    st.session_state.thread_config = config
    st.session_state.request_input = request_data

    result = graph.invoke(
        initial_state,
        config=config,
    )

    show_execution_result(result)


def resume_after_clarification(answers):
    """Resume the same interrupted LangGraph execution."""

    config = cast(
        RunnableConfig,
        st.session_state.thread_config,
    )

    result = graph.invoke(
        Command(resume=answers),
        config=config,
    )

    show_execution_result(result)

# --------------------------------------------------
# HEADER
# --------------------------------------------------

header_col, action_col = st.columns([5, 1])

with header_col:
    st.markdown("""
    <div class="brand">
        <div class="brand-icon">✳</div>
        TALENT MARKET SCOUT
    </div>
    """, unsafe_allow_html=True)

with action_col:
    if st.session_state.stage != "form":
        if st.button("New search", use_container_width=True):
            reset_application()
            st.rerun()


# --------------------------------------------------
# HERO
# --------------------------------------------------

st.markdown("""
<div class="hero">
    <div class="hero-kicker">✳ &nbsp; INTELLIGENCE FOR BETTER HIRING</div>
    <div class="hero-title">
        Find the talent.<br>Understand the market.
    </div>
    <div class="hero-desc">
        Turn hiring requirements into meaningful market insights.
        Explore real job postings, salary signals, employer demand
        and the skills shaping today's workforce.
    </div>
</div>
""", unsafe_allow_html=True)

st.write("")


# --------------------------------------------------
# FEATURE CARDS
# --------------------------------------------------

c1, c2, c3 = st.columns(3)

features = [
    ("◈", "Real job signals", "Explore actual job postings"),
    ("✧", "Market intelligence", "Understand salary and demand"),
    ("⌘", "Skill discovery", "Find in-demand capabilities"),
]

for col, feature in zip([c1, c2, c3], features):
    with col:
        st.markdown(f"""
        <div class="feature-card">
            <div class="feature-symbol">{feature[0]}</div>
            <div class="feature-name">{feature[1]}</div>
            <div class="feature-desc">{feature[2]}</div>
        </div>
        """, unsafe_allow_html=True)

st.write("")


# --------------------------------------------------
# STAGE 1: HIRING REQUEST FORM
# --------------------------------------------------

if st.session_state.stage == "form":

    st.markdown("""
    <div class="section-kicker">01 / HIRING BRIEF</div>
    <div class="section-heading">Let's define your search.</div>
    <div class="section-description">
        Share a few details about the position. Your AI scout will handle the research.
    </div>
    """, unsafe_allow_html=True)

    with st.container(border=True):

        with st.form("hiring_request_form"):

            col1, col2 = st.columns(2)

            with col1:
                role = st.text_input(
                    "Job role *",
                    placeholder="e.g. Python Developer",
                )

                location = st.text_input(
                    "Hiring location *",
                    placeholder="e.g. Delhi, India",
                )

                seniority = st.selectbox(
                    "Experience level",
                    [
                        "Entry-level",
                        "Junior",
                        "Mid-level",
                        "Senior",
                        "Lead",
                        "Any",
                    ],
                )

            with col2:
                work_mode = st.selectbox(
                    "Work arrangement",
                    ["Any", "Remote", "Hybrid", "Onsite"],
                )

                currency = st.selectbox(
                    "Salary currency",
                    ["INR", "USD", "GBP", "EUR"],
                )

                target = st.slider(
                    "Target job postings",
                    min_value=10,
                    max_value=100,
                    value=30,
                    step=5,
                )

            date_range = st.select_slider(
                "Posting date range",
                options=[7, 14, 30, 49, 60, 90],
                value=30,
                format_func=lambda x: f"Last {x} days",
            )

            details = st.text_area(
                "Additional context (optional)",
                placeholder="Specific skills, industry, or hiring preferences...",
                height=85,
            )

            submitted = st.form_submit_button(
                "✳   Discover the talent market",
                use_container_width=True,
            )

    if submitted:
        if not role.strip() or not location.strip():
            st.error("Please enter both the job role and hiring location.")

        else:
            request_data = {
                "role": role.strip(),
                "location": location.strip(),
                "seniority": None if seniority == "Any" else seniority,
                "work_mode": work_mode.lower(),
                "currency": currency,
                "target_postings": target,
                "date_range_days": date_range,
                "details": details.strip() or None,
            }

            try:
                with st.spinner("Your AI scout is understanding the hiring request..."):
                    execute_initial_request(request_data)

                st.rerun()

            except Exception as exc:
                st.session_state.execution_error = str(exc)
                st.error(f"Unable to start the research: {exc}")


# --------------------------------------------------
# STAGE 2: CLARIFICATION
# --------------------------------------------------

elif st.session_state.stage == "clarification":

    st.markdown("""
    <div class="section-kicker">02 / REQUEST CLARIFICATION</div>
    <div class="section-heading">Let's make your search more precise.</div>
    <div class="section-description">
        Your AI scout needs a little more context before continuing.
    </div>
    """, unsafe_allow_html=True)

    answers = {}

    questions = []

    for interruption in st.session_state.interruptions:
        payload = interruption.value
        questions.extend(payload.get("questions", []))

    with st.container(border=True):
        st.markdown("### A quick question")

        if not questions:
            st.warning("The agent requested clarification but did not provide question text.")
        else:
            with st.form("clarification_form"):

                for index, question in enumerate(questions):
                    st.markdown(f"**{question}**")

                    answer = st.text_input(
                        "Your answer",
                        key=f"clarification_answer_{index}",
                        placeholder="Enter your clarification...",
                    )

                    question_lower = question.lower()

                    if (
                        "specialization" in question_lower
                        or "engineering" in question_lower
                    ):
                        answers["role_specialization"] = answer

                    elif (
                        "location" in question_lower
                        or "city" in question_lower
                    ):
                        answers["location_scope"] = answer

                clarification_submitted = st.form_submit_button(
                    "Continue research →",
                    use_container_width=True,
                )

    if clarification_submitted:

        if not questions:
            st.error("No clarification question was provided.")
        elif any(not value.strip() for value in answers.values()):
            st.error("Please answer the clarification question before continuing.")
        else:
            try:
                with st.spinner("Updating your hiring request..."):
                    resume_answers = {
                        key: value.strip()
                        for key, value in answers.items()
                    }
                    resume_after_clarification(resume_answers)

                st.rerun()

            except Exception as exc:
                st.error(f"Unable to resume the agent: {exc}")


# --------------------------------------------------
# STAGE 3: COMPLETED REPORT
# --------------------------------------------------

elif st.session_state.stage == "completed":

    final_state = st.session_state.final_state or {}

    brief = final_state.get("market_brief")
    analysis = final_state.get("market_analysis") or {}
    postings = final_state.get("postings", [])

    st.markdown("""
    <div class="section-kicker">03 / MARKET INTELLIGENCE</div>
    <div class="section-heading">Your market report is ready.</div>
    <div class="section-description">
        Your AI scout has completed its research and generated the market findings.
    </div>
    """, unsafe_allow_html=True)

    if brief:

        recommendations = get_value(brief, "recommendations", {})
        outlook = get_value(brief, "hiring_outlook", "Not available")
        outlook = get_value(outlook, "value", outlook)

        m1, m2, m3 = st.columns(3)

        m1.metric("Unique job postings", len(postings))
        m2.metric("Employers identified", analysis.get("employer_count", 0))
        m3.metric("Search attempts", final_state.get("search_attempts", 0))

        with st.container(border=True):
            st.markdown("### Market overview")
            st.markdown(f"**Hiring outlook:** {outlook}")
            st.write(get_value(brief, "summary", ""))

        with st.container(border=True):
            st.markdown("### Recommended skills")

            skills = get_value(recommendations, "top_skills", []) or []

            if skills:
                skill_cols = st.columns(min(len(skills), 3))

                for index, skill in enumerate(skills):
                    with skill_cols[index % len(skill_cols)]:
                        st.success(skill)
            else:
                st.write("No skills were identified.")

        report_markdown = final_state.get("report_markdown", "")
        report_json = final_state.get("report_json", "")

        with st.expander("View complete market report"):
            st.markdown(report_markdown or "Markdown report unavailable.")

        if report_markdown:
            st.download_button(
                "Download Markdown report",
                data=report_markdown,
                file_name="talent_market_report.md",
                mime="text/markdown",
                use_container_width=True,
            )

        if report_json:
            st.download_button(
                "Download JSON report",
                data=report_json,
                file_name="talent_market_report.json",
                mime="application/json",
                use_container_width=True,
            )

        try:
            paths = save_reports(final_state)

            if paths[0]:
                st.caption("Reports also saved in your project's outputs folder.")

        except Exception as exc:
            st.warning(f"Could not save local report files: {exc}")

    else:
        st.warning("The graph finished, but no market brief was returned.")

    errors = final_state.get("errors", [])
    search_errors = final_state.get("search_errors", [])

    if errors or search_errors:
        with st.expander("Execution notes and warnings"):
            for error in errors + search_errors:
                st.warning(str(error))


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.markdown("""
<div class="footer">
    MADE FOR MORE INFORMED HIRING DECISIONS &nbsp; ✳ &nbsp; TALENT MARKET SCOUT
</div>
""", unsafe_allow_html=True)
