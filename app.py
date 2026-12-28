
from html import escape
from time import perf_counter

import pandas as pd
import streamlit as st

from agents.requirement_agent import PROPERTIES, build_requirements
from agents.literature_agent import retrieve_detailed
from agents.extraction_agent import extract
from agents.validation_agent import validate
from agents.ranking_agent import rank
from agents.evidence_agent import verify_evidence
from agents.recommendation_agent import recommend

from config import get_secret
from services.errors import ERRORS


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="MatSelect AI",
    page_icon="🔬",
    layout="wide"
)


# --------------------------------------------------
# CUSTOM DESIGN
# --------------------------------------------------

st.markdown(
    """
    <style>
    .hero {
        background: linear-gradient(120deg, #14213D, #0E6E72);
        color: #fff;
        padding: 1.8rem 2rem;
        border-radius: 16px;
    }

    .hero h1 {
        color: #fff;
        margin: 0;
        padding: 0;
        font-size: 2.2rem;
    }

    .hero p {
        margin: .5rem 0 0;
        color: #D5E6EE;
    }

    .flow {
        display: flex;
        flex-wrap: wrap;
        gap: .4rem;
        margin: 1rem 0;
    }

    .flow span {
        background: #fff;
        border: 1px solid #DCE3EF;
        border-top: 3px solid #F2A93B;
        border-radius: 8px;
        padding: .45rem .7rem;
        font-size: .85rem;
    }

    .card {
        background: #fff;
        border: 1px solid #DCE3EF;
        border-left: 5px solid #0E8C7F;
        border-radius: 12px;
        padding: 1rem 1.2rem;
        margin-bottom: .7rem;
    }

    .card b {
        font-size: 1.05rem;
    }

    .card small {
        color: #56627A;
    }

    [data-testid="stMetric"] {
        background: #fff;
        border: 1px solid #DCE3EF;
        border-radius: 12px;
        padding: .8rem 1rem;
    }
    </style>

    <div class="hero">
        <h1>MatSelect AI</h1>
        <p>
        Condition-aware materials selection,
        with the scientific evidence behind every ranking.
        </p>
    </div>
    """,
    unsafe_allow_html=True
)


# --------------------------------------------------
# SEVEN-AGENT WORKFLOW
# --------------------------------------------------

AGENTS = [
    "Requirement analysis",
    "Literature retrieval",
    "Information extraction",
    "Condition validation",
    "Material ranking",
    "Evidence verification",
    "Recommendation"
]

st.markdown(
    '<div class="flow">'
    + "".join(
        f"<span>{i}. {agent}</span>"
        for i, agent in enumerate(AGENTS, 1)
    )
    + "</div>",
    unsafe_allow_html=True
)


# --------------------------------------------------
# SIDEBAR: USER REQUIREMENTS
# --------------------------------------------------

with st.sidebar:

    st.header("Your requirements")

    with st.form("inputs"):

        component = st.text_input(
            "Component",
            "Automotive brake disc"
        )

        application = st.selectbox(
            "Application",
            [
                "Automotive",
                "Aerospace",
                "Energy",
                "General"
            ]
        )

        prop = st.selectbox(
            "Target property",
            list(PROPERTIES),
            index=1
        )

        threshold_defaults = {
            "Yield strength": 300.0,
            "Thermal conductivity": 40.0,
            "Hardness": 300.0,
            "Density": 8.0
        }

        if st.session_state.get("_threshold_property") != prop:

            st.session_state["threshold"] = threshold_defaults[prop]

            st.session_state["_threshold_property"] = prop

        if prop == "Density":

            threshold_label = "Maximum density (g/cm³)"

        else:

            threshold_label = (
                f"Minimum {prop.lower()} "
                f"({PROPERTIES[prop][0]})"
            )

        threshold = st.number_input(
            threshold_label,
            min_value=0.0,
            key="threshold",
            help=(
                "For density, lower values are preferred. "
                "For other properties, higher values are preferred."
            )
        )

        temperature = st.number_input(
            "Operating temperature (°C)",
            value=500.0,
            help=(
                "Enter the required operating temperature. "
                "Enter 0 only if temperature should not be checked."
            )
        )

        environment = st.selectbox(
            "Environment",
            [
                "Not specified",
                "Humid",
                "Corrosive",
                "Oxidising"
            ]
        )

        if prop == "Density":

            max_density = None

        else:

            max_density = st.number_input(
                "Additional maximum density (g/cm³, 0 = none)",
                min_value=0.0,
                value=0.0,
                help=(
                    "Optional additional density constraint."
                )
            )

        candidates = st.text_input(
            "Candidate materials (optional — leave blank for auto discovery)",
            ""
        )

        with st.expander("Ranking weights"):

            weights = {
                key: st.slider(
                    key.title(),
                    0,
                    100,
                    default
                )
                for key, default in {
                    "relevance": 30,
                    "condition": 50,
                    "completeness": 20
                }.items()
            }

        run = st.form_submit_button(
            "Find materials",
            type="primary",
            width="stretch"
        )

    if not get_secret("GEMINI_API_KEY"):

        st.caption(
            "Gemini API key is not configured. "
            "AI extraction and explanations may be limited."
        )


# --------------------------------------------------
# RUN THE SEVEN AGENTS
# --------------------------------------------------

if run:

    with st.status(
        "Running seven agents...",
        expanded=False
    ) as status:

        ERRORS.clear()

        timing = {}
        clock = [None, 0.0]

        def step(i):

            now = perf_counter()

            if clock[0]:

                timing[clock[0]] = now - clock[1]

            clock[:] = [
                AGENTS[i - 1] if i else None,
                now
            ]

            if i:

                status.update(
                    label=f"Agent {i}: {AGENTS[i - 1]}"
                )

        # Agent 1: Requirement analysis
        step(1)

        req = build_requirements(
            component,
            application,
            prop,
            threshold,
            temperature,
            environment,
            max_density,
            candidates
        )

        # Agent 2: Literature retrieval & automatic material discovery
        step(2)

        papers, records, lit_meta = retrieve_detailed(req)
        discovered_materials = lit_meta.get("discovered_materials", [])
        effective_materials = (
            req["candidates"]
            if req.get("discovery_mode") == "manual" and req.get("candidates")
            else discovered_materials
        )

        # Agent 3: Information extraction
        step(3)

        raw = extract(req, papers, discovered_materials=effective_materials)

        # Agent 6: Evidence verification
        step(6)

        verified, dropped = verify_evidence(
            papers,
            raw
        )

        # Agent 4: Condition validation
        step(4)

        evidence = validate(
            req,
            verified
        )

        # Agent 5: Material ranking
        step(5)

        ranking = rank(
            req,
            papers,
            records,
            evidence,
            weights,
            discovered_materials=effective_materials
        )

        # Agent 7: Recommendation
        step(7)

        summary = recommend(
            req,
            ranking,
            evidence
        )

        step(0)

        outputs = [
            "Auto discovery" if req.get("discovery_mode") == "auto" else f"{len(req['candidates'])} candidates",
            f"{len(papers)} papers, {len(discovered_materials)} discovered, {len(records)} database records",
            f"{len(raw)} values extracted",
            f"{len(evidence)} of {len(verified)} in supported units",
            f"{len(ranking)} materials ranked",
            f"{len(verified)} kept, {dropped} removed",
            "Report written"
        ]

        metrics = [
            {
                "Agent": agent,
                "Output": output,
                "Seconds": round(
                    timing.get(agent, 0),
                    2
                )
            }
            for agent, output in zip(AGENTS, outputs)
        ]

        status.update(
            label=(
                "Finished with warnings"
                if ERRORS
                else "Analysis complete"
            ),
            state="complete"
        )

    st.session_state.result = (
        req,
        papers,
        evidence,
        dropped,
        ranking,
        summary
    )

    st.session_state.extra = (
        metrics,
        list(ERRORS)
    )


# --------------------------------------------------
# DISPLAY RESULTS
# --------------------------------------------------

if "result" not in st.session_state:

    st.info(
        "Set your requirements in the sidebar, "
        "then select Find materials."
    )

    st.stop()


req, papers, evidence, dropped, ranking, summary = (
    st.session_state.result
)

metrics, errors = st.session_state.extra


# --------------------------------------------------
# ERROR MESSAGES
# --------------------------------------------------

for message in errors:

    st.error(
        str(message) + " Results may be incomplete."
    )


# --------------------------------------------------
# VERIFIED RECOMMENDATION
# --------------------------------------------------

matched = [
    row
    for row in ranking
    if row.get("Status") == "Verified match"
]

if matched:

    st.success(
        f"Verified recommendation: "
        f"{matched[0]['Material']} meets the checked conditions."
    )

else:

    st.warning(
        "No material has all checked conditions verified, "
        "so none is recommended yet."
    )


# --------------------------------------------------
# TOP THREE MATERIAL CARDS
# --------------------------------------------------

st.subheader("Material ranking overview")

if ranking:

    columns = st.columns(3)

    for column, row in zip(columns, ranking[:3]):

        column.markdown(
            f"""
            <div class="card">
                <small>{escape(str(row.get("Status", "")))}</small>
                <br>
                <b>{escape(str(row.get("Material", "")))}</b>
                <br>
                Preliminary rating:
                {row.get("Score", 0)}/100
                <br>
                <small>
                {escape(str(row.get("Explanation", "")))}
                </small>
            </div>
            """,
            unsafe_allow_html=True
        )

else:

    st.info("No materials were ranked.")


# --------------------------------------------------
# NO-PAPER WARNING
# --------------------------------------------------

if not papers:

    st.warning(
        "No papers were returned. Check your connection "
        "or OpenAlex service, or try a broader component name."
    )


# --------------------------------------------------
# DASHBOARD METRICS
# --------------------------------------------------

a, b, c, d = st.columns(4)

a.metric(
    "Papers retrieved",
    len(papers)
)

b.metric(
    "Verified values",
    len(evidence)
)

c.metric(
    "Evidence values passing checks",
    sum(
        item.get("condition") == "Match"
        for item in evidence
    )
)

d.metric(
    "Unsupported claims removed",
    dropped
)


# --------------------------------------------------
# SIX DASHBOARD TABS
# --------------------------------------------------

t1, t2, t3, t4, t5, t6 = st.tabs(
    [
        "Comparison",
        "Literature evidence",
        "Sources",
        "Report",
        "Agent metrics",
        "Materials databases"
    ]
)


# --------------------------------------------------
# TAB 1: MATERIAL COMPARISON
# --------------------------------------------------

with t1:

    st.subheader("Material comparison and ranking")

    if ranking:

        available_statuses = sorted(
            {
                row.get("Status", "Unknown")
                for row in ranking
            }
        )

        show = st.multiselect(
            "Show status",
            available_statuses,
            available_statuses
        )

        table = pd.DataFrame(
            [
                row
                for row in ranking
                if row.get("Status", "Unknown") in show
            ]
        )

        if not table.empty:

            st.dataframe(
                table,
                hide_index=True,
                width="stretch",
                column_config={
                    "Score": st.column_config.ProgressColumn(
                        min_value=0,
                        max_value=100,
                        format="%.1f"
                    )
                }
            )

            chart_columns = [
                name
                for name in [
                    "Relevance",
                    "Condition",
                    "Completeness"
                ]
                if name in table.columns
            ]

            if chart_columns:

                st.bar_chart(
                    table.set_index("Material")[chart_columns],
                    stack=False,
                    color=[
                        "#14213D",
                        "#0E8C7F",
                        "#F2A93B"
                    ][:len(chart_columns)]
                )

            st.caption(
                "JARVIS: computational structure/composition "
                "metadata only. AIST: official reference database "
                "link; this build does not import AIST property "
                "records automatically. Composite measurements "
                "are not assigned to pure constituent materials."
            )

            st.download_button(
                "Export ranking (CSV)",
                table.to_csv(index=False),
                "ranking.csv",
                "text/csv"
            )

        else:

            st.info("No materials match the selected statuses.")

    else:

        st.info("Add candidate materials to rank them.")


# --------------------------------------------------
# SOURCE LINK HELPER
# --------------------------------------------------

def link(paper):

    url = str(paper.get("source_url") or "")

    if url.startswith("https://"):

        return (
            f'<a href="{escape(url)}" target="_blank">'
            f'Open source</a>'
        )

    return ""


# --------------------------------------------------
# TAB 2: SCIENTIFIC LITERATURE EVIDENCE
# --------------------------------------------------

with t2:

    st.subheader("Extracted scientific evidence")

    if not evidence:

        st.info(
            f"No verifiable {req['property'].lower()} "
            "values were found in these abstracts."
        )

    for item in evidence:

        paper_index = item.get("paper")

        if (
            not isinstance(paper_index, int)
            or paper_index < 0
            or paper_index >= len(papers)
        ):

            continue

        paper = papers[paper_index]

        temperature_value = item.get("temperature_c")

        if temperature_value is None:

            temperature_text = "Temperature not stated"

        else:

            temperature_text = (
                f"{temperature_value:g} °C"
            )

        st.markdown(
            f"""
            <div class="card">
                <b>
                    {escape(str(item.get("material", "Unknown")))}:
                    {item.get("value", 0):g}
                    {escape(str(item.get("unit", "")))}
                </b>
                <br>
                {temperature_text}.
                Condition:
                {escape(str(item.get("condition", "Unknown")))}.
                Extracted by:
                {escape(str(item.get("method", "Unknown")))}.
                <br>
                “{escape(str(item.get("excerpt", "")))}”
                <br>
                <small>
                    {escape(str(paper.get("title", "Untitled")))}
                    ({escape(str(paper.get("year", "Year unknown")))})
                </small>
                {link(paper)}
            </div>
            """,
            unsafe_allow_html=True
        )


# --------------------------------------------------
# TAB 3: RESEARCH SOURCES
# --------------------------------------------------

with t3:

    st.subheader("Retrieved scientific papers")

    if not papers:

        st.info("No scientific papers are available.")

    for paper in papers:

        crossref_check = (
            "DOI found in Crossref"
            if paper.get("crossref_metadata")
            else "Not confirmed by Crossref"
        )

        st.markdown(
            f"""
            <div class="card">
                <b>
                    {escape(str(paper.get("title", "Untitled")))}
                </b>
                <br>
                <small>
                    {escape(str(paper.get("year", "Year unknown")))}.
                    {crossref_check}.
                </small>
                {link(paper)}
            </div>
            """,
            unsafe_allow_html=True
        )


# --------------------------------------------------
# TAB 4: RECOMMENDATION REPORT
# --------------------------------------------------

with t4:

    st.subheader("Material selection report")

    st.markdown(summary)

    report_text = (
        f"# Materials Selection Report\n\n"
        f"Component: {req['component']}\n\n"
        f"Application: {req['application']}\n\n"
        f"Target property: {req['property']}\n\n"
        f"Required threshold: {req['threshold']}\n\n"
        f"Operating temperature: {req['temperature_c']} °C\n\n"
        f"Environment: {req['environment']}\n\n"
        f"## Recommendation\n\n"
        f"{summary}\n"
    )

    st.download_button(
        "Download report",
        report_text,
        "materials_selection_report.md",
        "text/markdown"
    )


# --------------------------------------------------
# TAB 5: AGENT PERFORMANCE METRICS
# --------------------------------------------------

with t5:

    st.subheader("Seven-agent execution metrics")

    st.dataframe(
        pd.DataFrame(metrics),
        hide_index=True,
        width="stretch"
    )

    st.caption(
        "Execution time measures the time recorded for each "
        "agent during this run. It is not an accuracy score."
    )


# --------------------------------------------------
# TAB 6: EXTERNAL MATERIALS DATABASES
# --------------------------------------------------

with t6:

    st.subheader("External materials databases")

    st.markdown("### NIST JARVIS")

    st.write(
        "JARVIS provides computational materials information "
        "including structures, compositions and related data. "
        "Its computational records do not automatically establish "
        "measured thermal conductivity, yield strength, corrosion "
        "resistance or service temperature."
    )

    st.link_button(
        "Open NIST JARVIS",
        "https://jarvis.nist.gov/"
    )

    st.divider()

    st.subheader("AIST Thermophysical Property Database")

    st.write(
        "AIST TPDS provides public thermophysical property data "
        "and browser-based searching. This version links to the "
        "official database and does not scrape it or claim an "
        "undocumented API connection."
    )

    st.link_button(
        "Open AIST TPDS",
        "https://tpds.db.aist.go.jp/"
    )

    st.divider()

    st.caption(
        "Use source records only when the material grade, phase, "
        "measurement temperature, units and provenance match "
        "the requirement."
    )
