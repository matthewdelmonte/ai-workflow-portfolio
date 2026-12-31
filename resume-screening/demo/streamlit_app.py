"""Resume Screening demo.

Shows a saved report first. Visitors can also run the n8n workflow live, using
only the fictional samples. This app sends sample names, never resume text.
"""

import json
import re
import threading
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
import streamlit as st

REPO_URL = "https://github.com/matthewdelmonte/ai-workflow-portfolio"
VIDEO_URL = "https://www.youtube.com/watch?v=KpS3ydmBLtw"
SAVED_REPORT = Path(__file__).parent / "saved_report.json"
TIMEOUT_SECONDS = 90

JOB = "job-description"
UNREADABLE_JOB = "job-description-image-only"
RESUMES = {
    "maren-oakfield": "Maren Oakfield (PDF)",
    "tobin-ashgrove": "Tobin Ashgrove (Word)",
    "isolde-penwarrow": "Isolde Penwarrow (PDF)",
}
COLORS = {
    "Strong": "green", "Good": "blue", "Partial": "orange", "Limited": "red",
    "met": "green", "partial": "orange", "missing": "red",
}

LIMIT_MESSAGE = (
    "The demo has reached its limit for today. The saved report below shows a real result."
)
OFFLINE_MESSAGE = (
    "The live demo isn't available right now. The saved report below shows a real result."
)


def today() -> str:
    return datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d")


def safe(text) -> str:
    """Show text exactly as written, without Markdown or math formatting."""
    return re.sub(r"([\\`*_{}\[\]()#+!|$~<>:-])", r"\\\1", str(text or ""))


def get_settings():
    """Return the webhook URL and token, or None if they aren't set up."""
    try:
        return st.secrets["N8N_WEBHOOK_URL"], st.secrets["N8N_WEBHOOK_TOKEN"]
    except (KeyError, FileNotFoundError):
        return None


@st.cache_resource
def shared_state():
    """Shared by all visitors, so the app stops calling n8n once the limit is reached."""
    return {"limit_reached_on": None, "lock": threading.Lock()}


@st.cache_data
def load_saved_report():
    return json.loads(SAVED_REPORT.read_text(encoding="utf-8"))


def call_workflow(settings, job_id, resume_ids):
    """Run the n8n workflow and always return a dictionary with a status."""
    url, token = settings
    shared = shared_state()
    if shared["limit_reached_on"] == today():
        return {"status": "limit_reached", "message": LIMIT_MESSAGE}
    if not shared["lock"].acquire(blocking=False):
        return {"status": "busy", "message": "Someone else is running the demo. Try again in about 20 seconds."}
    try:
        response = requests.post(
            url,
            json={"job_id": job_id, "resume_ids": resume_ids},
            headers={"X-Demo-Token": token},
            timeout=TIMEOUT_SECONDS,
        )
        result = response.json()
    except (requests.RequestException, ValueError) as error:
        print(f"Demo request failed: {type(error).__name__}")
        return {"status": "offline", "message": OFFLINE_MESSAGE}
    finally:
        shared["lock"].release()

    status = result.get("status") if isinstance(result, dict) else None
    if status not in {"success", "failed", "limit_reached", "invalid"}:
        print(f"Unexpected demo response: HTTP {response.status_code}")
        return {"status": "offline", "message": OFFLINE_MESSAGE}
    if status == "limit_reached" or result.get("runs_left_today") == 0:
        shared["limit_reached_on"] = today()
    if status == "limit_reached":
        result["message"] = LIMIT_MESSAGE
    return result


def show_report(report):
    st.subheader(safe(report["role_title"]), anchor=False)
    st.caption(f"Requisition: {safe(report['requisition_id'])}")
    for reason in report.get("review_reasons", []):
        st.warning(f"Manual review needed: {safe(reason)}")

    candidates = report["candidates"]
    st.dataframe(
        [
            {
                "Candidate": c["candidate_name"],
                "Match": c["match_percent"],
                "Rating": c["rating"],
                "Shortlist": "Yes" if c["shortlisted"] else "No",
            }
            for c in candidates
        ],
        column_config={
            "Match": st.column_config.ProgressColumn(format="%d%%", min_value=0, max_value=100)
        },
        hide_index=True,
        width="stretch",
    )

    for tab, c in zip(st.tabs([c["candidate_name"] for c in candidates]), candidates):
        with tab:
            st.badge(f"{c['match_percent']}% {c['rating']}", color=COLORS[c["rating"]])
            st.write(safe(c["summary"]))
            if c["below_minimum"]:
                st.warning(
                    "Below the stated minimum: "
                    + "; ".join(safe(item) for item in c["below_minimum"])
                    + ". This doesn't change the score. The reviewer decides."
                )
            for r in c["requirements"]:
                with st.container(border=True):
                    left, right = st.columns([2, 3])
                    with left:
                        st.markdown(f"**{safe(r['text'])}**")
                        st.badge(r["status"].capitalize(), color=COLORS[r["status"]])
                        st.caption(f"{r['type'].capitalize()}. Job description: “{safe(r['source_quote'])}”")
                    with right:
                        st.markdown(f"**Evidence:** {safe(r['evidence'])}")
                        if r["suggestion"]:
                            st.markdown(f"**Suggestion:** {safe(r['suggestion'])}")
            st.info(f"**Suggested next step:** {safe(c['recommendation'])}")

    if report.get("not_assessable"):
        items = "; ".join(safe(item["text"]) for item in report["not_assessable"])
        st.caption(f"Listed but not scored, because a resume can't show it: {items}")


def main():
    st.set_page_config(page_title="Resume Screening Demo", page_icon="📄")
    st.title("Resume Screening Demo", anchor=False)
    st.write(
        "Scores resumes against a job description and shows the evidence behind every "
        "rating. Claude rates the evidence, code calculates the score, and a person decides."
    )
    st.markdown(f"[Watch the 2-minute video]({VIDEO_URL}) · [View the code]({REPO_URL})")
    st.caption(
        "Every person, company, and resume here is fictional. This is a portfolio "
        "demonstration, not a hiring tool."
    )

    settings = get_settings()
    result = st.session_state.get("result")

    with st.container(border=True):
        st.subheader("Run it live", anchor=False)
        if settings is None:
            st.info(OFFLINE_MESSAGE)
        chosen = st.multiselect(
            "Sample resumes",
            options=list(RESUMES),
            default=list(RESUMES),
            format_func=RESUMES.get,
            disabled=settings is None,
        )
        run, fail = st.columns(2)
        run_clicked = run.button(
            "Screen these resumes", type="primary", width="stretch",
            disabled=settings is None or not chosen,
        )
        fail_clicked = fail.button(
            "Trigger a failure", width="stretch", disabled=settings is None,
            help="Submits a scanned job description with no readable text.",
        )
        st.caption(
            "A live run takes about 20 seconds. Runs are limited each day to control cost. "
            "The demo starts from the samples' text and skips reading the PDF and Word files."
        )

        if run_clicked or fail_clicked:
            with st.spinner("Running the workflow..."):
                if run_clicked:
                    result = call_workflow(settings, JOB, chosen)
                else:
                    result = call_workflow(settings, UNREADABLE_JOB, ["maren-oakfield"])
            st.session_state["result"] = result

        if result and result["status"] == "failed":
            st.error(f"The run stopped at **{safe(result['failed_step'])}**: {safe(result['message'])}")
            st.caption("The failure was logged with the step and the reason.")
        elif result and result["status"] != "success":
            st.warning(result["message"])

    if result and result["status"] == "success":
        st.success(f"Live result, finished in {result['seconds']} seconds.")
        show_report(result)
    else:
        saved = load_saved_report()
        st.info(f"Saved report from a real run on {saved['recorded_on']}.")
        show_report(saved)

    st.divider()
    st.caption(
        f"Want to use your own files? [Import the workflow]({REPO_URL}/tree/main/resume-screening#try-it-yourself) "
        "into your own n8n account with your own Claude key."
    )


main()
