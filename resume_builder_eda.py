"""
Resume Builder — Exploratory Data Analysis Pipeline
Project ID: P_101 | Python Edition

Run:
    python resume_builder_eda.py --input data/dataset.csv --dictionary data/data_dictionary_resume_builder.csv --output-dir outputs

Dependencies:
    pandas, numpy, matplotlib
"""

from __future__ import annotations

import argparse
import json
import os
import tempfile
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "matplotlib_cache"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

EXPECTED_COLUMNS = [
    "resume_id", "user_id", "resume_title", "is_public", "template",
    "accent_color", "full_name", "profession", "email", "location",
    "linkedin_url", "website_url", "professional_summary", "skills",
    "experience_company", "experience_position", "experience_start_date",
    "experience_end_date", "experience_is_current", "experience_description",
    "project_name", "project_type", "project_description",
    "education_institution", "education_degree", "education_field",
    "education_gpa", "graduation_date",
]

CATEGORICAL_COLUMNS = [
    "template", "profession", "location", "experience_position",
    "project_type", "education_degree", "education_field",
]

DATE_COLUMNS = ["experience_start_date", "experience_end_date"]


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Resume Builder dataset EDA.")
    parser.add_argument("--input", default="data/dataset.csv", help="Input resume dataset CSV.")
    parser.add_argument(
        "--dictionary",
        default="data/data_dictionary_resume_builder.csv",
        help="Data dictionary CSV used for schema cross-checking.",
    )
    parser.add_argument("--output-dir", default="outputs", help="Directory for reports and charts.")
    return parser.parse_args()


def load_inputs(dataset_path: Path, dictionary_path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load the dataset and dictionary; fail early when files are unavailable."""
    if not dataset_path.is_file():
        raise FileNotFoundError(f"Dataset file not found: {dataset_path}")
    if not dictionary_path.is_file():
        raise FileNotFoundError(f"Data dictionary file not found: {dictionary_path}")
    return pd.read_csv(dataset_path), pd.read_csv(dictionary_path)


def validate_schema(data: pd.DataFrame, dictionary: pd.DataFrame) -> dict:
    """Check required columns, duplicate IDs, dictionary coverage, and flag domains."""
    missing_columns = sorted(set(EXPECTED_COLUMNS) - set(data.columns))
    unexpected_columns = sorted(set(data.columns) - set(EXPECTED_COLUMNS))
    if missing_columns:
        raise ValueError(f"Required columns missing from dataset: {missing_columns}")

    dictionary_column = "column_name"
    if dictionary_column not in dictionary.columns:
        raise ValueError("Data dictionary must contain a 'column_name' field.")

    dictionary_fields = set(dictionary[dictionary_column].dropna().astype(str))
    data_fields = set(data.columns)
    dictionary_missing = sorted(data_fields - dictionary_fields)

    duplicate_resume_ids = int(data["resume_id"].duplicated().sum())
    duplicate_user_ids = int(data["user_id"].duplicated().sum())
    invalid_public_values = sorted(
        set(pd.to_numeric(data["is_public"], errors="coerce").dropna().unique()) - {0, 1}
    )
    invalid_current_values = sorted(
        set(pd.to_numeric(data["experience_is_current"], errors="coerce").dropna().unique()) - {0, 1}
    )

    return {
        "row_count": int(len(data)),
        "column_count": int(data.shape[1]),
        "missing_required_columns": missing_columns,
        "unexpected_columns": unexpected_columns,
        "dictionary_fields_missing": dictionary_missing,
        "duplicate_resume_ids": duplicate_resume_ids,
        "duplicate_user_ids": duplicate_user_ids,
        "invalid_is_public_values": [int(v) for v in invalid_public_values],
        "invalid_experience_is_current_values": [int(v) for v in invalid_current_values],
    }


def clean_data(data: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Trim whitespace, normalize binary flags, and parse date/GPA fields without imputation."""
    cleaned = data.copy()
    original_missing = int(cleaned.isna().sum().sum())

    text_columns = cleaned.select_dtypes(include=["object", "string"]).columns
    for column in text_columns:
        cleaned[column] = cleaned[column].map(lambda value: value.strip() if isinstance(value, str) else value)

    for flag in ["is_public", "experience_is_current"]:
        cleaned[flag] = pd.to_numeric(cleaned[flag], errors="coerce").astype("Int64")

    cleaned["experience_start_date_parsed"] = pd.to_datetime(
        cleaned["experience_start_date"], format="%Y-%m", errors="coerce"
    )
    end_date_text = cleaned["experience_end_date"].replace(
        {"Present": "2026-10", "present": "2026-10", "PRESENT": "2026-10"}
    )
    cleaned["experience_end_date_parsed"] = pd.to_datetime(end_date_text, format="%Y-%m", errors="coerce")

    cleaned["education_gpa_numeric"] = pd.to_numeric(
        cleaned["education_gpa"].astype(str).str.extract(r"([0-9]+(?:\.[0-9]+)?)")[0],
        errors="coerce",
    )
    cleaned["graduation_year_numeric"] = pd.to_numeric(cleaned["graduation_date"], errors="coerce")

    cleaning_summary = {
        "missing_cells_before_cleaning": original_missing,
        "missing_cells_after_cleaning": int(cleaned.isna().sum().sum()),
        "rows_before": int(len(data)),
        "rows_after": int(len(cleaned)),
        "note": "No rows were dropped and no missing resume content was imputed.",
    }
    return cleaned, cleaning_summary


def engineer_features(data: pd.DataFrame) -> pd.DataFrame:
    """Create descriptive analytical features from existing columns only."""
    featured = data.copy()
    featured["skill_count"] = featured["skills"].fillna("").astype(str).apply(
        lambda value: len([item for item in value.split("|") if item.strip()])
    )
    featured["summary_word_count"] = featured["professional_summary"].fillna("").astype(str).apply(
        lambda value: len(value.split())
    )
    duration_months = (
        (featured["experience_end_date_parsed"].dt.year - featured["experience_start_date_parsed"].dt.year) * 12
        + (featured["experience_end_date_parsed"].dt.month - featured["experience_start_date_parsed"].dt.month)
    )
    featured["experience_duration_months"] = duration_months.mask(duration_months < 0)
    featured["has_linkedin"] = featured["linkedin_url"].fillna("").astype(str).str.strip().ne("")
    featured["has_website"] = featured["website_url"].fillna("").astype(str).str.strip().ne("")
    featured["has_project"] = featured["project_name"].fillna("").astype(str).str.strip().ne("")
    return featured


def analyze_data(data: pd.DataFrame) -> tuple[dict, dict[str, pd.Series]]:
    """Compute descriptive statistics and frequency distributions."""
    skill_series = data["skills"].fillna("").astype(str).str.split("|").explode().str.strip()
    skill_series = skill_series[skill_series.ne("")]

    distributions = {
        "templates": data["template"].value_counts(),
        "professions": data["profession"].value_counts().head(10),
        "degrees": data["education_degree"].value_counts(),
        "top_skills": skill_series.value_counts().head(15),
        "visibility": data["is_public"].map({0: "Private", 1: "Public"}).value_counts(),
        "experience_status": data["experience_is_current"].map({0: "Past role", 1: "Current role"}).value_counts(),
    }

    gpa = data["education_gpa_numeric"].dropna()
    duration = data["experience_duration_months"].dropna()
    summary_words = data["summary_word_count"]

    metrics = {
        "records": int(len(data)),
        "columns": int(len(EXPECTED_COLUMNS)),
        "unique_resume_ids": int(data["resume_id"].nunique()),
        "unique_user_ids": int(data["user_id"].nunique()),
        "null_cells_in_original_fields": int(data[EXPECTED_COLUMNS].isna().sum().sum()),
        "private_resumes": int((data["is_public"] == 0).sum()),
        "public_resumes": int((data["is_public"] == 1).sum()),
        "average_skills_per_resume": float(np.round(data["skill_count"].mean(), 2)),
        "total_skill_mentions": int(len(skill_series)),
        "average_summary_words": float(np.round(summary_words.mean(), 2)),
        "gpa_mean": float(np.round(gpa.mean(), 2)) if not gpa.empty else None,
        "gpa_median": float(np.round(gpa.median(), 2)) if not gpa.empty else None,
        "experience_duration_mean_months": float(np.round(duration.mean(), 2)) if not duration.empty else None,
        "experience_duration_median_months": float(np.round(duration.median(), 2)) if not duration.empty else None,
    }
    return metrics, distributions


def create_visualizations(distributions: dict[str, pd.Series], output_dir: Path) -> list[str]:
    """Save 6 descriptive EDA charts as PNG files."""
    output_dir.mkdir(parents=True, exist_ok=True)
    generated: list[str] = []

    chart_specs = [
        ("templates", "Resume Template Usage", "Template", "Resume records", False),
        ("professions", "Most Common Professional Profiles", "Resume records", "Profession", True),
        ("degrees", "Education Degree Distribution", "Resume records", "Degree", True),
        ("top_skills", "Most Frequently Listed Skills", "Skill mentions", "Skill", True),
    ]

    for key, title, xlabel, ylabel, horizontal in chart_specs:
        series = distributions[key].sort_values(ascending=True) if horizontal else distributions[key]
        fig, ax = plt.subplots(figsize=(9, 4.5))
        if horizontal:
            ax.barh(series.index.astype(str), series.values, color="#2563EB")
            ax.set_xlabel(xlabel)
            ax.set_ylabel(ylabel)
        else:
            ax.bar(series.index.astype(str), series.values, color="#4F46E5")
            ax.set_xlabel(xlabel)
            ax.set_ylabel(ylabel)
            ax.tick_params(axis="x", rotation=15)
        ax.set_title(title, fontsize=12, weight="bold")
        ax.grid(axis="x" if horizontal else "y", alpha=0.25)
        fig.tight_layout()
        filename = f"{key}.png"
        fig.savefig(output_dir / filename, dpi=160, bbox_inches="tight")
        plt.close(fig)
        generated.append(filename)

    for key, title in [
        ("visibility", "Resume Visibility Distribution"),
        ("experience_status", "Experience Status Distribution"),
    ]:
        series = distributions[key]
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.pie(series.values, labels=series.index.astype(str), autopct="%1.1f%%", startangle=90)
        ax.set_title(title, fontsize=12, weight="bold")
        fig.tight_layout()
        filename = f"{key}.png"
        fig.savefig(output_dir / filename, dpi=160, bbox_inches="tight")
        plt.close(fig)
        generated.append(filename)

    return generated


def save_outputs(
    data: pd.DataFrame,
    metrics: dict,
    validation: dict,
    cleaning: dict,
    output_dir: Path,
) -> None:
    """Persist processed dataset and JSON EDA summary."""
    output_dir.mkdir(parents=True, exist_ok=True)
    data.to_csv(output_dir / "resume_dataset_processed.csv", index=False)

    report = {
        "project_id": "P_101",
        "project_title": "Resume Builder: AI-Assisted Resume Creation and Management Platform (Python)",
        "metrics": metrics,
        "schema_validation": validation,
        "cleaning_summary": cleaning,
    }
    with (output_dir / "eda_summary.json").open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, ensure_ascii=False)


def main() -> None:
    args = parse_arguments()
    dataset_path = Path(args.input)
    dictionary_path = Path(args.dictionary)
    output_dir = Path(args.output_dir)

    raw_data, dictionary = load_inputs(dataset_path, dictionary_path)
    validation = validate_schema(raw_data, dictionary)
    cleaned_data, cleaning_summary = clean_data(raw_data)
    featured_data = engineer_features(cleaned_data)
    metrics, distributions = analyze_data(featured_data)
    charts = create_visualizations(distributions, output_dir)
    save_outputs(featured_data, metrics, validation, cleaning_summary, output_dir)

    print("Resume Builder EDA completed.")
    print(f"Records: {metrics['records']}")
    print(f"Original dataset columns: {len(EXPECTED_COLUMNS)}")
    print(f"Unique resume IDs: {metrics['unique_resume_ids']}")
    print(f"Missing cells in original fields: {metrics['null_cells_in_original_fields']}")
    print(f"Charts generated: {', '.join(charts)}")
    print(f"Output directory: {output_dir.resolve()}")


if __name__ == "__main__":
    main()
