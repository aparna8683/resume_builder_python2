# Project Synopsis — Resume Builder (Python Edition)

**Programme:** HCLTech Career Shaper Programme | IVth Year Industry Project | 2026–27

| Field | Details |
| :--- | :--- |
| **Project Title** | Resume Builder (Python): AI-Assisted Resume Creation, Management & EDA Platform |
| **Project No.** | P_101 |
| **Domain** | Python Web Development (Starlette / Uvicorn / SQLite) + Gen-AI + Data Analytics |
| **Difficulty** | Advanced |
| **Duration** | 4 Weeks (IVth Year Industry Project, Session 2026–27) |
| **Format** | Individual Project (1 Learner) |
| **Learner Name** | Aparna Singh |
| **Roll Number** | 2300321530042 |
| **College / Campus** | ABES Engineering College, Ghaziabad |
| **Mentor Name** | Amit Bhatnagar |
| **Submission Date** | 31 October 2026 (Academic Session 2026–27) |

---

## 1. Problem Statement

Job seekers, students, and working professionals often struggle to create clear, consistent, and ATS-friendly resumes. Resume information is commonly scattered across documents, and repeated manual editing makes it difficult to maintain multiple role-specific versions, choose a suitable layout, and present experience, projects, and skills in a structured way. This project addresses that problem through a self-contained **Python** web application and accompanying **Python EDA pipeline**.

1. **Who:** Students, fresh graduates, job seekers, and working professionals who need to prepare or update resumes for different roles.
2. **What:** Manual resume creation is time-consuming and inconsistent across versions.
3. **When & Where:** During internship and job applications, placement preparation, career transitions, and periodic updates.
4. **Why:** A poorly structured resume makes qualifications harder to evaluate and increases repetitive formatting effort.
5. **How:** A Python-powered web application (**Starlette + Uvicorn + Jinja2 + SQLite**) with structured resume sections, 4 layout templates, 10 accent colors, AI-assisted summary and bullet enhancement (with offline Python fallbacks), text import parsing, live preview, print-to-PDF export, public sharing, and an executable EDA pipeline (`resume_builder_eda.py`).

## 2. Proposed Solution & Approach

Resume Builder (Python) replicates the full feature set of the MERN Resume Builder in a pure Python stack that runs locally with zero external database setup:
- **Authentication:** `bcrypt` password hashing + `PyJWT` HTTP-only cookies and Bearer tokens (`/login`, `/register`, `/api/users/*`).
- **Resume Management:** Create, edit, duplicate, delete, upload profile photos, and toggle public sharing (`/dashboard`, `/builder/<id>`, `/preview/<id>`, `/api/resume/*`).
- **Templates & Styling:** `classic`, `modern`, `minimal`, and `minimal-image` layouts with 10 accent color presets and `@media print` PDF export.
- **AI Services:** OpenAI/Gemini-compatible `httpx` integration (`/api/ai/enhance-pro-sum`, `/api/ai/enhance-job-desc`, `/api/ai/upload-resume`) with deterministic offline Python fallbacks.
- **Data & EDA Component:** `scripts/generate_dataset.py` produces a 500-row × 28-column synthetic dataset (`data/dataset.csv`) and companion `data/data_dictionary_resume_builder.csv`, analyzed by `resume_builder_eda.py`.

## 3. System Architecture

![Resume Builder (Python) High-Level System Architecture](../screenshots/architecture_python.png)

*Figure 1: Resume Builder (Python) — System Architecture and Main Data Flow (Project ID: P_101).*

## 4. Technology Stack

| Layer | Technologies / Tools |
| :--- | :--- |
| **Presentation / UI** | Jinja2 Templates, HTML5, CSS3 (Grid/Flexbox, `@media print` PDF export) |
| **Backend & API** | Python 3.13, Starlette, Uvicorn (ASGI), `python-multipart` |
| **Database** | SQLite (`sqlite3`) with automatic table initialization (`users`, `resumes`) |
| **Authentication & Security** | `PyJWT` (HS256), `bcrypt` password hashing, field validation/sanitization |
| **AI & Document Parsing** | `httpx` OpenAI/Gemini-compatible client + regex/rule-based Python fallbacks |
| **Data & EDA Pipeline** | `pandas`, `numpy`, `matplotlib` |
| **Testing & Quality** | Python `unittest`, `httpx.ASGITransport` end-to-end API/HTML test suite |

## 5. Dataset Used

- **Dataset File:** `data/dataset.csv` — **500 synthetic resume records × 28 columns**.
- **Data Dictionary:** `data/data_dictionary_resume_builder.csv` — **28 field definitions** (`column_name, data_type, sample_value_1, sample_value_2, sample_value_3, nullable, description_fill_in`).
- **Schema:** `resume_id`, `user_id`, `resume_title`, `is_public`, `template`, `accent_color`, `full_name`, `profession`, `email`, `location`, `linkedin_url`, `website_url`, `professional_summary`, `skills`, `experience_company`, `experience_position`, `experience_start_date`, `experience_end_date`, `experience_is_current`, `experience_description`, `project_name`, `project_type`, `project_description`, `education_institution`, `education_degree`, `education_field`, `education_gpa`, `graduation_date`.
- **Data Quality Profile:** `0` missing cells detected across original fields; `500` unique `resume_id` and `500` unique `user_id` values. All records are synthetic.

## 6. Key Results & Metrics

From `outputs/eda_summary.json`:
- **Dataset Size & Uniqueness:** `500` records, `28` original columns, `500` unique `resume_id`, `500` unique `user_id`.
- **Completeness:** `0` null cells in original fields.
- **Template Representation:** `classic`: `148` (29.6%), `modern`: `136` (27.2%), `minimal`: `112` (22.4%), `minimal-image`: `104` (20.8%).
- **Visibility:** `403` private (80.6%) and `97` public (19.4%).
- **Skills:** `4,004` total skill mentions, averaging `8.01` skills per resume; top mentions include `GitHub` (198), `SQL` (196), `Node.js` (195), `Docker` (192), `NumPy` (191).
- **GPA & Experience Duration:** Mean GPA `8.17`, median GPA `8.16`; mean experience duration `31.05` months, median `27.0` months.

## 7. Challenges Faced & How Resolved

1. **Representing Nested Resume Sections in Flat CSV:** The live SQLite/application schema stores arrays of `experience`, `project`, and `education` entries, while the flat CSV uses one representative entry per row (`28` columns) with pipe-separated (`|`) skills. `resume_builder_eda.py` expands `skills` only during frequency counting while preserving original columns.
2. **AI Reliability Without External Keys:** `app/ai_service.py` checks for `OPENAI_API_KEY` / `GEMINI_API_KEY` and transparently falls back to deterministic Python summary normalization, bullet formatting, and regex extraction when offline.
3. **Zero-Setup Local Execution:** Replacing MongoDB + Node + Vite with SQLite + Starlette + Jinja2 allows running the full system locally with `python main.py`.

## 8. References

1. Original MERN Reference Repository: https://github.com/aparna8683/resume_builder
2. Starlette Documentation: https://www.starlette.io/
3. Uvicorn Documentation: https://www.uvicorn.org/
4. Jinja2 Documentation: https://jinja.palletsprojects.com/
5. Pandas Documentation: https://pandas.pydata.org/docs/
6. Matplotlib Documentation: https://matplotlib.org/stable/

## 9. Ethical Compliance Declaration

- All records in `data/dataset.csv` are synthetic and used strictly for academic demonstration and EDA.
- Real user passwords are hashed with `bcrypt`, and access to private resumes is enforced via JWT authentication.
- AI-assisted resume text should be reviewed by users for factual accuracy before submission.

**Learner:** Aparna Singh | **Roll No.:** 2300321530042 | **Project ID:** P_101 | **Date:** 31 October 2026
