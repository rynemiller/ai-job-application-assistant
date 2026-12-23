import streamlit as st

import api_client as api
from api_client import ApiError

STATUSES = ["saved", "applied", "interviewing", "offer", "rejected"]

st.set_page_config(page_title="AI Job Application Assistant", layout="wide")
st.title("AI Job Application Assistant")
st.caption("See how well you fit a job, and track every application.")

# ---------- Sidebar: resume ----------
with st.sidebar:
    st.header("Your resume")
    if "resume_id" in st.session_state:
        st.success(f"Using resume #{st.session_state.resume_id}")
    uploaded = st.file_uploader("Upload a PDF", type="pdf")
    if uploaded and st.button("Save resume"):
        try:
            resume = api.upload_resume(uploaded.name, uploaded.getvalue())
            st.session_state.resume_id = resume["id"]
            st.rerun()
        except ApiError as error:
            st.error(str(error))


def render_analysis(analysis: dict) -> None:
    st.metric("Fit score", f"{analysis['fit_score']} / 100")
    st.write(analysis["summary"])
    left, right = st.columns(2)
    left.subheader("Matched skills")
    left.write("\n".join(f"- {s}" for s in analysis["matched_skills"]))
    right.subheader("Missing skills")
    right.write("\n".join(f"- {s}" for s in analysis["missing_skills"]))
    st.subheader("Suggestions")
    st.write("\n".join(f"- {s}" for s in analysis["suggestions"]))
    with st.expander("Evidence from your resume"):
        for quote in analysis.get("evidence", []):
            st.markdown(f"> {quote}")


def render_job(job_id: int) -> None:
    job = api.get_job(job_id)

    status = st.selectbox("Status", STATUSES, index=STATUSES.index(job["status"]), key=f"status-{job_id}")
    if status != job["status"]:
        api.update_job(job_id, status=status)
        st.rerun()

    if job["analysis_status"] == "pending":
        st.info("Analysis in progress. This usually takes under 15 seconds.")
        st.button("Refresh", key=f"refresh-{job_id}")
        return
    if job["analysis_status"] == "failed":
        st.error(f"Analysis failed: {job['analysis_error']}")
        if st.button("Retry", key=f"retry-{job_id}"):
            api.retry_analysis(job_id)
            st.rerun()
        return

    render_analysis(job["analysis"])

    if st.button("Tailor my resume bullets", key=f"tailor-{job_id}"):
        with st.spinner("Rewriting bullets..."):
            st.session_state[f"tailored-{job_id}"] = api.tailor(job_id)
    tailored = st.session_state.get(f"tailored-{job_id}")
    if tailored:
        for bullet in tailored["bullets"]:
            st.markdown(f"**Before:** {bullet['original']}")
            st.markdown(f"**After:** {bullet['rewritten']}")
            st.caption(bullet["reason"])


analyze_tab, tracker_tab = st.tabs(["Analyze a job", "My applications"])

# ---------- Tab 1: new job ----------
with analyze_tab:
    if "resume_id" not in st.session_state:
        st.info("Upload your resume in the sidebar first.")
    else:
        with st.form("new_job", clear_on_submit=True):
            title = st.text_input("Job title")
            company = st.text_input("Company")
            description = st.text_area("Job description", height=300)
            submitted = st.form_submit_button("Analyze fit")
        if submitted:
            try:
                api.create_job(title, company, description, st.session_state.resume_id)
                st.success("Analysis started. Open My applications to see it.")
            except ApiError as error:
                st.error(str(error))

# ---------- Tab 2: tracker ----------
with tracker_tab:
    try:
        summary = api.stats()
        cols = st.columns(len(STATUSES) + 1)
        cols[0].metric("Total", summary["total"])
        for col, name in zip(cols[1:], STATUSES):
            col.metric(name.title(), summary["by_status"].get(name, 0))

        chosen = st.selectbox("Show", ["all"] + STATUSES)
        for job in api.list_jobs(None if chosen == "all" else chosen):
            score = job["fit_score"] if job["fit_score"] is not None else "..."
            with st.expander(f"{job['title']} at {job['company']} (fit {score})"):
                render_job(job["id"])
    except ApiError as error:
        st.error(str(error))