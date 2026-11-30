# Project Code Documentation — Resume Builder (Python)

**Project ID:** P_101 | **Student:** Aparna Singh | **College:** ABES Engineering College, Ghaziabad | **Dataset:** `data/dataset.csv` (500 rows × 28 columns)

---

## 1. Project Overview

This Python project implements both:
1. **Full-Stack Web Application (`main.py` + `app/`):** A runnable Python web application built with Starlette, Uvicorn, Jinja2, SQLite, `bcrypt`, and `PyJWT` supporting user accounts, resume CRUD, 4 templates, 10 accent colors, AI enhancement/parsing (with offline Python fallbacks), public sharing, and print-to-PDF export.
2. **Synthetic Data & Exploratory Data Analysis Pipeline (`scripts/generate_dataset.py` + `resume_builder_eda.py`):** Generates the 500 × 28 dataset and data dictionary, validates schema and domains, performs conservative cleaning without imputation, engineers descriptive features, and exports summary metrics + 6 PNG visualizations.

> **Scope Note (Sections 11–20):** Supervised machine learning is not trained on the 28-column dataset because the schema contains no verified target/label column (such as interview outcome or match label). Accordingly, `resume_builder_eda.py` focuses on schema validation, cleaning, feature engineering, descriptive EDA, and visualization rather than inventing synthetic labels or accuracy scores.

---

## 2. Repository & Module Map

| Path | Purpose |
| :--- | :--- |
| `main.py` | ASGI entrypoint running Uvicorn on `127.0.0.1:8000`. |
| `app/config.py` | Environment variables (`HOST`, `PORT`, `DB_PATH`, `JWT_SECRET`, `OPENAI_*`). |
| `app/database.py` | SQLite schema creation and CRUD operations for `users` and `resumes`. |
| `app/auth.py` | `bcrypt` password hashing, `PyJWT` signing/verification, session cookies. |
| `app/validation.py` | Input sanitization and strict field whitelisting for resume updates. |
| `app/ai_service.py` | LLM API integration (`httpx`) + deterministic offline Python fallbacks. |
| `app/routes_users.py` | REST endpoints `/api/users/*`. |
| `app/routes_resumes.py` | REST endpoints `/api/resume/*` including public sharing. |
| `app/routes_ai.py` | REST endpoints `/api/ai/*`. |
| `app/routes_web.py` | Jinja2 HTML routes (`/`, `/login`, `/register`, `/dashboard`, `/builder/{id}`, `/preview/{id}`). |
| `scripts/generate_dataset.py` | Generates `data/dataset.csv` (500 × 28) and `data/data_dictionary_resume_builder.csv`. |
| `resume_builder_eda.py` | Executes schema validation, cleaning, feature engineering, EDA, and chart export. |
| `scripts/generate_architecture_diagram.py` | Generates `screenshots/architecture_python.png`. |
| `tests/test_app.py` | Automated `unittest` suite covering web routes, REST APIs, dataset, and EDA. |

---

## 3. EDA Pipeline Steps (`resume_builder_eda.py`)

1. **Importing Libraries:** `pandas`, `numpy`, `matplotlib`, `argparse`, `json`, `pathlib`.
2. **Loading Inputs:** `load_inputs()` reads `data/dataset.csv` and `data/data_dictionary_resume_builder.csv` with explicit `FileNotFoundError` guards.
3. **Dataset Inspection & Schema Validation:** `validate_schema()` checks all 28 `EXPECTED_COLUMNS`, cross-checks `column_name` coverage against the data dictionary, checks `resume_id`/`user_id` uniqueness, and verifies `{0, 1}` domains on `is_public` and `experience_is_current`.
4. **Conservative Data Cleaning:** `clean_data()` trims text whitespace, converts flags to nullable `Int64`, parses `YYYY-MM` dates (interpreting `"Present"` as `2026-10` solely for duration calculation without mutating the source column), extracts numeric GPA from `"X.XX/10"`, and preserves all 500 rows with 0 imputation.
5. **Feature Engineering:** `engineer_features()` derives `skill_count`, `summary_word_count`, `experience_duration_months`, `has_linkedin`, `has_website`, and `has_project`.
6. **Descriptive EDA & Charts:** `analyze_data()` and `create_visualizations()` export `outputs/resume_dataset_processed.csv`, `outputs/eda_summary.json`, and 6 PNG charts (`templates.png`, `professions.png`, `degrees.png`, `top_skills.png`, `visibility.png`, `experience_status.png`).

---

## 4. Execution & Validation

```powershell
# 1. Start the Python web application
python main.py

# 2. Generate dataset and data dictionary (500 x 28)
python scripts/generate_dataset.py

# 3. Run the EDA pipeline
python resume_builder_eda.py --input data/dataset.csv --dictionary data/data_dictionary_resume_builder.csv --output-dir outputs

# 4. Run automated tests
python -m unittest discover -s tests -v
```
