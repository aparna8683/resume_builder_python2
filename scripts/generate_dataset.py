"""Generate the 500 x 28 synthetic dataset.csv and data_dictionary_resume_builder.csv."""

from __future__ import annotations

import argparse
import random
from pathlib import Path
from typing import Any

import pandas as pd

TEMPLATES = ["classic", "modern", "minimal", "minimal-image"]
TEMPLATE_WEIGHTS = [0.264, 0.254, 0.254, 0.228]

ACCENT_COLORS = [
    "#4F46E5", "#2563EB", "#0D9488", "#059669", "#D97706",
    "#E11D48", "#7C3AED", "#475569", "#1E293B", "#991B1B",
]

PROFESSIONS = [
    "Product Designer", "Frontend Developer", "Computer Science Student",
    "Web Developer", "Backend Developer", "Software Engineer",
    "DevOps Engineer", "Full Stack Developer", "Data Analyst", "AI/ML Engineer",
]

LOCATIONS = [
    "Noida, India", "Ghaziabad, India", "Bengaluru, India", "Pune, India",
    "Hyderabad, India", "Delhi, India", "Mumbai, India", "Chennai, India",
]

FIRST_NAMES = [
    "Aarav", "Ananya", "Rohan", "Priya", "Vikram", "Sneha", "Kabir", "Meera",
    "Aditya", "Kavya", "Arjun", "Ishita", "Nikhil", "Diya", "Siddharth", "Neha",
]
LAST_NAMES = [
    "Sharma", "Verma", "Singh", "Gupta", "Patel", "Kumar", "Mehta", "Joshi",
    "Agarwal", "Nair", "Reddy", "Malhotra", "Kapoor", "Bansal", "Rao", "Iyer",
]

SKILLS_POOL = [
    "Python", "Starlette", "FastAPI", "SQL", "SQLite", "PostgreSQL", "MongoDB",
    "Java", "JavaScript", "React.js", "Node.js", "HTML", "CSS", "Tailwind CSS",
    "Docker", "GitHub", "Redis", "Pandas", "NumPy", "PyTorch", "Figma", "System Design",
]

COMPANIES = [
    "TechNova Solutions", "CloudCraft Labs", "DataPulse Systems", "PixelForge Studio",
    "FinEdge Analytics", "NextGen Softworks", "Infinitum Digital", "CoreStack AI",
]

PROJECT_TYPES = [
    "Web Application", "AI/ML Platform", "REST API Service",
    "Data Analytics Dashboard", "Developer Tool",
]

INSTITUTIONS = [
    "ABES Engineering College", "AKTU Lucknow", "Delhi Technological University",
    "VIT Vellore", "NIT Kurukshetra", "IIIT Allahabad", "SRM Institute",
]

DEGREES = ["B.Tech", "M.Tech", "BCA", "MCA", "B.E.", "B.Sc.", "MBA"]
FIELDS = [
    "Computer Science", "Artificial Intelligence & Machine Learning",
    "Information Technology", "Data Science", "Software Engineering",
]

COLUMN_DESCRIPTIONS = {
    "resume_id": "Unique synthetic identifier for each resume record.",
    "user_id": "Unique synthetic identifier of the resume owner.",
    "resume_title": "User-assigned resume document title.",
    "is_public": "Binary visibility flag (1 = public shareable link, 0 = private).",
    "template": "Selected resume layout template (classic, modern, minimal, minimal-image).",
    "accent_color": "Hex accent color code selected in the builder.",
    "full_name": "Candidate full name stored in personal_info.",
    "profession": "Target job title or professional headline.",
    "email": "Synthetic contact email address.",
    "location": "Candidate city and country.",
    "linkedin_url": "Profile URL on LinkedIn.",
    "website_url": "Personal portfolio or website URL.",
    "professional_summary": "Candidate professional summary paragraph.",
    "skills": "Pipe-separated (|) list of technical and professional skills.",
    "experience_company": "Representative employer name from experience section.",
    "experience_position": "Job title held in the representative experience entry.",
    "experience_start_date": "Start month of experience in YYYY-MM format.",
    "experience_end_date": "End month in YYYY-MM format or 'Present' when current.",
    "experience_is_current": "Binary flag indicating active role (1 = current, 0 = past).",
    "experience_description": "Summary of responsibilities and achievements for the role.",
    "project_name": "Representative project title.",
    "project_type": "Category or domain of the representative project.",
    "project_description": "Concise technical summary of the project.",
    "education_institution": "College or university name.",
    "education_degree": "Academic degree title (e.g., B.Tech, MCA, MBA).",
    "education_field": "Field of study or specialization.",
    "education_gpa": "Academic GPA string formatted out of 10 (e.g., 8.45/10).",
    "graduation_date": "Graduation year as integer (e.g., 2025).",
}


def generate_rows(num_rows: int = 500, seed: int = 42) -> list[dict[str, Any]]:
    """Generate deterministic 28-column synthetic resume records."""
    rng = random.Random(seed)
    rows: list[dict[str, Any]] = []

    for i in range(1, num_rows + 1):
        first = rng.choice(FIRST_NAMES)
        last = rng.choice(LAST_NAMES)
        full_name = f"{first} {last}"
        slug = f"{first.lower()}.{last.lower()}{i}"
        profession = rng.choice(PROFESSIONS)
        template = rng.choices(TEMPLATES, weights=TEMPLATE_WEIGHTS, k=1)[0]
        is_public = 1 if rng.random() < 0.19 else 0
        is_current = 1 if rng.random() < 0.23 else 0

        start_year = rng.randint(2019, 2024)
        start_month = rng.randint(1, 12)
        start_date = f"{start_year}-{start_month:02d}"

        if is_current:
            end_date = "Present"
        else:
            dur_months = rng.randint(6, 42)
            total_months = start_year * 12 + (start_month - 1) + dur_months
            end_year, end_m_zero = divmod(total_months, 12)
            if end_year > 2026 or (end_year == 2026 and end_m_zero + 1 > 9):
                end_year, end_m_zero = 2026, 8
            end_date = f"{end_year}-{end_m_zero + 1:02d}"

        skill_count = rng.randint(5, 11)
        chosen_skills = rng.sample(SKILLS_POOL, k=skill_count)
        gpa_val = round(rng.uniform(6.8, 9.6), 2)
        grad_year = rng.randint(2018, 2027)

        rows.append(
            {
                "resume_id": f"R{i:04d}",
                "user_id": f"U{i:04d}",
                "resume_title": f"{first}'s {profession} Resume",
                "is_public": is_public,
                "template": template,
                "accent_color": rng.choice(ACCENT_COLORS),
                "full_name": full_name,
                "profession": profession,
                "email": f"{slug}@example.com",
                "location": rng.choice(LOCATIONS),
                "linkedin_url": f"https://www.linkedin.com/in/{slug}",
                "website_url": f"https://{first.lower()}{last.lower()}{i}.dev",
                "professional_summary": (
                    f"Results-driven {profession} experienced in {', '.join(chosen_skills[:3])} "
                    f"with a focus on clean architecture, reliability, and measurable delivery."
                ),
                "skills": "|".join(chosen_skills),
                "experience_company": rng.choice(COMPANIES),
                "experience_position": profession,
                "experience_start_date": start_date,
                "experience_end_date": end_date,
                "experience_is_current": is_current,
                "experience_description": (
                    f"Designed and delivered scalable modules using {chosen_skills[0]} and {chosen_skills[1]}, "
                    f"improving maintainability and API throughput."
                ),
                "project_name": f"{chosen_skills[0]} Resume Analytics Suite",
                "project_type": rng.choice(PROJECT_TYPES),
                "project_description": (
                    f"Built an end-to-end {chosen_skills[0]} application featuring automated validation, "
                    f"clean UI workflows, and structured reporting."
                ),
                "education_institution": rng.choice(INSTITUTIONS),
                "education_degree": rng.choice(DEGREES),
                "education_field": rng.choice(FIELDS),
                "education_gpa": f"{gpa_val:.2f}/10",
                "graduation_date": grad_year,
            }
        )
    return rows


def build_data_dictionary(df: pd.DataFrame) -> pd.DataFrame:
    """Build 7-column data dictionary CSV matching the project template."""
    records: list[dict[str, Any]] = []
    for col in df.columns:
        non_null = df[col].dropna()
        unique_vals = non_null.unique().tolist()
        sample_source = unique_vals[:3] if len(unique_vals) >= 3 else non_null.head(3).tolist()
        samples = [str(sample_source[idx]) if idx < len(sample_source) else "" for idx in range(3)]
        dtype_str = "int64" if pd.api.types.is_integer_dtype(df[col]) else "object"
        records.append(
            {
                "column_name": col,
                "data_type": dtype_str,
                "sample_value_1": samples[0],
                "sample_value_2": samples[1],
                "sample_value_3": samples[2],
                "nullable": "Yes" if df[col].isna().any() else "No",
                "description_fill_in": COLUMN_DESCRIPTIONS.get(col, col),
            }
        )
    return pd.DataFrame(records)


def generate_files(output_dir: Path, num_rows: int = 500, seed: int = 42) -> tuple[Path, Path]:
    """Write dataset.csv and data_dictionary_resume_builder.csv to output_dir."""
    if num_rows <= 0:
        raise ValueError("num_rows must be positive.")
    output_dir.mkdir(parents=True, exist_ok=True)
    dataset_path = output_dir / "dataset.csv"
    dictionary_path = output_dir / "data_dictionary_resume_builder.csv"

    df = pd.DataFrame(generate_rows(num_rows=num_rows, seed=seed))
    dict_df = build_data_dictionary(df)

    df.to_csv(dataset_path, index=False)
    dict_df.to_csv(dictionary_path, index=False)
    return dataset_path, dictionary_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate 500x28 Resume Builder dataset and data dictionary.")
    parser.add_argument("--rows", type=int, default=500)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "data",
    )
    args = parser.parse_args()
    dataset_path, dictionary_path = generate_files(args.output_dir, args.rows, args.seed)
    df = pd.read_csv(dataset_path)
    print(f"Generated {dataset_path} ({df.shape[0]} rows x {df.shape[1]} cols)")
    print(f"Generated {dictionary_path}")


if __name__ == "__main__":
    main()
