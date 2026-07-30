import streamlit as st

from analyzer import extract_text_from_upload
import config
from llm_client import call_llm_or_local

st.set_page_config(page_title="Resume Job Matcher", page_icon="📄", layout="wide")

st.title("Resume vs Job Description Matcher")
st.caption("Upload or paste a resume, paste a job description, and get a fit score with recommendations.")

col_resume, col_jd = st.columns(2)

with col_resume:
    st.subheader("Resume")
    resume_file = st.file_uploader(
        "Upload resume (PDF, DOCX, or TXT)",
        type=["pdf", "docx", "txt"],
        key="resume_upload",
    )
    resume_paste = st.text_area(
        "Or paste resume text",
        height=280,
        placeholder="Paste your resume content here if you don't have a file...",
        key="resume_paste",
    )

with col_jd:
    st.subheader("Job Description")
    jd_text = st.text_area(
        "Paste job description",
        height=360,
        placeholder="Paste the full job description here...",
        key="jd_text",
    )

analyze_clicked = st.button("Analyze Match", type="primary", use_container_width=True)


def get_resume_text() -> str | None:
    if resume_file is not None:
        return extract_text_from_upload(resume_file)
    if resume_paste.strip():
        return resume_paste.strip()
    return None


if analyze_clicked:
    resume_text = get_resume_text()
    job_text = jd_text.strip()

    if not resume_text:
        st.error("Please upload a resume file or paste resume text.")
        st.stop()
    if not job_text:
        st.error("Please paste a job description.")
        st.stop()

    # If a model provider is configured but API key is missing, warn the user.
    if config.MODEL_PROVIDER == "gemini" and not config.GEMINI_API_KEY:
        st.warning("MODEL_PROVIDER is 'gemini' but GEMINI_API_KEY is not set. Running the built-in deterministic analyzer instead.")
    if config.MODEL_PROVIDER == "openai" and not config.OPENAI_API_KEY:
        st.warning("MODEL_PROVIDER is 'openai' but OPENAI_API_KEY is not set. Running the built-in deterministic analyzer instead.")

    with st.spinner("Analyzing — this may take a few seconds..."):
        result = call_llm_or_local(resume_text, job_text)

    st.divider()

    score_col, rec_col = st.columns([1, 2])
    with score_col:
        st.metric("Matching Score", f"{result.matching_score}%")
        st.progress(min(result.matching_score / 100, 1.0))

    with rec_col:
        rec = result.recommendation
        st.markdown(f"### Recommendation: :{rec.color}[{rec.verdict}]")
        st.write(rec.reason)

    detail_col1, detail_col2 = st.columns(2)

    with detail_col1:
        st.subheader("Matching Skills")
        if result.matching_skills:
            for skill in result.matching_skills:
                st.markdown(f"- ✅ {skill}")
        else:
            st.info("No directly matched skills found in the job description.")

    with detail_col2:
        st.subheader("Missing Skills")
        if result.missing_skills:
            for skill in result.missing_skills:
                st.markdown(f"- ❌ {skill}")
        else:
            st.success("You match all skills detected in the job description.")

    st.subheader("Preparation Tips")
    for index, tip in enumerate(result.preparation_tips, start=1):
        st.markdown(f"{index}. {tip}")

    st.subheader("Steps for Further Help")
    for index, step in enumerate(result.further_help_steps, start=1):
        st.markdown(f"{index}. {step}")

    with st.expander("View structured output (JSON)"):
        st.json(result.to_dict())

    with st.expander("View extracted resume text"):
        st.text(resume_text[:5000] + ("..." if len(resume_text) > 5000 else ""))
