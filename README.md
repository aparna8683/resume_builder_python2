# Resume Builder (Python)

A complete Python version of the `resume_builder` project using **Starlette**, **Uvicorn**, **Jinja2**, **SQLite**, **bcrypt**, and **PyJWT**, paired with the **500 × 28 synthetic dataset**, **data dictionary**, **EDA pipeline (`resume_builder_eda.py`)**, **architecture diagram**, **application screenshots**, and **project documentation**.

## Included Deliverables

- **Web Application (`main.py`, `app/`, `templates/`, `static/`):**
  - Authentication (`/login`, `/register`, `/api/users/*`) with `bcrypt` and `PyJWT`
  - Resume CRUD, duplication, image upload, and public sharing (`/dashboard`, `/builder/<id>`, `/preview/<id>`, `/api/resume/*`)
  - 4 templates (`classic`, `modern`, `minimal`, `minimal-image`), 10 accent colors, and `@media print` PDF export
  - AI summary/job-description enhancement & resume text parsing (`/api/ai/*`) with offline Python fallbacks
- **Dataset & EDA Pipeline:**
  - `scripts/generate_dataset.py` — Generates `data/dataset.csv` (500 rows × 28 columns) and `data/data_dictionary_resume_builder.csv`
  - `resume_builder_eda.py` — Validates schema, cleans conservatively, engineers features, and outputs `outputs/resume_dataset_processed.csv`, `outputs/eda_summary.json`, and 6 PNG charts
- **Documentation & Screenshots:**
  - `docs/PROJECT_SYNOPSIS.md`
  - `docs/PROJECT_CODE_DOCUMENTATION.md`
  - `docs/PROJECT_SCREENSHOTS_AND_EVIDENCE.md`
  - `screenshots/` — Live app screenshots (`01_landing.png` .. `06_dashboard_with_resume.png`) and `architecture_python.png`

## Quick Start

```cmd
cd "C:\Users\aparn\OneDrive\Desktop\Main_Projects\resume_builder\resume_builder_python"
pip install -r requirements.txt
python main.py
```

Open `http://127.0.0.1:8000` in your browser.

### Run Dataset Generator & EDA Pipeline

```cmd
python scripts/generate_dataset.py
python resume_builder_eda.py --input data/dataset.csv --dictionary data/data_dictionary_resume_builder.csv --output-dir outputs
```

### Run Automated Tests

```cmd
python -m unittest discover -s tests -v
```
