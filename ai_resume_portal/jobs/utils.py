# jobs/utils.py
import io
from pathlib import Path

from PyPDF2 import PdfReader
from docx import Document

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# A basic skill list - extend as needed
SKILL_KEYWORDS = [
    "python", "django", "flask", "rest", "api", "html", "css", "javascript",
    "react", "angular", "vue", "sql", "postgres", "mysql", "git", "docker",
    "aws", "tensorflow", "pytorch", "nlp"
]

def extract_text_from_pdf(file_obj):
    reader = PdfReader(file_obj)
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"
    return text

def extract_text_from_docx(file_obj):
    document = Document(file_obj)
    lines = [p.text for p in document.paragraphs]
    return "\n".join(lines)

def parse_resume_file(uploaded_file):
    """
    uploaded_file: InMemoryUploadedFile or TemporaryUploadedFile
    returns: parsed_text (str), total_words (int), skills_str (comma separated)
    """
    ext = Path(uploaded_file.name).suffix.lower()

    # read bytes and create buffer
    file_bytes = uploaded_file.read()
    buffer = io.BytesIO(file_bytes)

    text = ""
    if ext == ".pdf":
        text = extract_text_from_pdf(buffer)
    elif ext == ".docx":
        text = extract_text_from_docx(buffer)
    else:
        # fallback: try decode
        try:
            text = file_bytes.decode(errors='ignore')
        except Exception:
            text = ""

    # simple cleanup
    words = [w.lower().strip(".,()[]:;\"'") for w in text.split()]
    total_words = len(words)

    found_skills = []
    for skill in SKILL_KEYWORDS:
        if skill in words:
            found_skills.append(skill.capitalize())

    skills_str = ", ".join(found_skills)

    # reset file pointer so Django can save the file afterwards
    uploaded_file.seek(0)

    return text, total_words, skills_str

def compute_matches_for_resume(resume, top_k=5):
    """
    Compute TF-IDF cosine similarity between resume.parsed_text and all OPEN jobs.
    Save or return a list of (job, score, matched_skills).
    score is scaled 0-100.
    """
    from .models import Job, Match  # local import to avoid circular

    # get open jobs
    jobs = Job.objects.filter(status='open')
    if not jobs.exists():
        return []

    job_texts = []
    job_objs = []
    for job in jobs:
        # create a single text blob for this job: title + description + required_skills
        skills_blob = ""
        if isinstance(job.required_skills, (list, tuple)):
            skills_blob = " ".join(job.required_skills)
        elif isinstance(job.required_skills, str):
            skills_blob = job.required_skills

        job_text = f"{job.title} {job.description or ''} {skills_blob}"
        job_texts.append(job_text)
        job_objs.append(job)

    # corpus: resume text + all job texts
    corpus = [resume.parsed_text or ""] + job_texts

    # TF-IDF vectorize
    vectorizer = TfidfVectorizer(stop_words='english', max_features=5000)
    try:
        tfidf = vectorizer.fit_transform(corpus)
    except ValueError:
        # empty corpus fallback
        return []

    resume_vec = tfidf[0]
    job_vecs = tfidf[1:]

    cos_sims = cosine_similarity(resume_vec, job_vecs).flatten()  # shape (n_jobs,)

    results = []
    for job, sim in zip(job_objs, cos_sims):
        # matched skills heuristic: intersection between job.required_skills and resume.main_skills
        matched = []
        resume_skills = [s.strip().lower() for s in (resume.main_skills or "").split(",") if s.strip()]
        job_skills = []
        if isinstance(job.required_skills, (list, tuple)):
            job_skills = [s.strip().lower() for s in job.required_skills]
        elif isinstance(job.required_skills, str):
            job_skills = [s.strip().lower() for s in job.required_skills.split(",")]

        for sk in job_skills:
            if sk and sk in resume_skills:
                matched.append(sk)

        score_0_100 = float(sim) * 100.0
        results.append({
            "job": job,
            "score": round(score_0_100, 2),
            "matched_skills": matched
        })

    # sort desc by score and keep top_k
    results_sorted = sorted(results, key=lambda x: x["score"], reverse=True)[:top_k]

    # optionally save Match objects (clear previous matches for this resume)
    Match.objects.filter(resume=resume).delete()
    match_objs = []
    for r in results_sorted:
        m = Match.objects.create(
            resume=resume,
            job=r["job"],
            match_score=r["score"],
            matched_skills=r["matched_skills"]
        )
        match_objs.append(m)

    return results_sorted

def resume_matches_job(resume, job, threshold=50):
    if not resume.main_skills or not job.required_skills:
        return False

    # Handle resume.main_skills (string → set)
    resume_skills = {
        s.strip().lower() for s in resume.main_skills.split(',')
        if s.strip()
    }
    
    # Handle job.required_skills (JSONField list → set)
    job_skills = set()
    if isinstance(job.required_skills, list):
        job_skills = {s.strip().lower() for s in job.required_skills if s}
    elif isinstance(job.required_skills, str):
        job_skills = {s.strip().lower() for s in job.required_skills.split(',') if s.strip()}

    if not job_skills:
        return False

    match_count = len(resume_skills & job_skills)
    score = (match_count / len(job_skills)) * 100

    return score >= threshold
