"""End-to-end tests for Resume Builder Python API and web routes."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import httpx

from app import config, create_app, database


class TestResumeBuilderPython(unittest.IsolatedAsyncioTestCase):
    """Verify user auth, resume CRUD, validation, AI fallbacks, and HTML routes."""

    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        tmp_path = Path(self._tmp_dir.name)
        self._orig_db = config.DB_PATH
        self._orig_uploads = config.UPLOADS_DIR
        config.DB_PATH = tmp_path / "test_resume_builder.db"
        config.UPLOADS_DIR = tmp_path / "uploads"
        database.init_db(config.DB_PATH)
        self.app = create_app()

    def tearDown(self) -> None:
        config.DB_PATH = self._orig_db
        config.UPLOADS_DIR = self._orig_uploads
        self._tmp_dir.cleanup()

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            transport=httpx.ASGITransport(app=self.app),
            base_url="http://testserver",
        )

    async def _register_and_get_headers(self, client: httpx.AsyncClient, email: str = "alex@example.com") -> dict[str, str]:
        resp = await client.post(
            "/api/users/register",
            json={"name": "Alex Smith", "email": email, "password": "Password123!"},
        )
        self.assertEqual(resp.status_code, 201)
        token = resp.json()["sessionToken"]
        return {"Authorization": f"Bearer {token}"}

    async def test_health_and_home(self) -> None:
        async with self._client() as client:
            health = await client.get("/health")
            self.assertEqual(health.status_code, 200)
            self.assertEqual(health.json()["status"], "ok")

            home = await client.get("/")
            self.assertEqual(home.status_code, 200)
            self.assertIn("ResumeBuilder", home.text)

    async def test_register_login_and_profile(self) -> None:
        async with self._client() as client:
            headers = await self._register_and_get_headers(client)
            me = await client.get("/api/users/data", headers=headers)
            self.assertEqual(me.status_code, 200)
            self.assertEqual(me.json()["user"]["email"], "alex@example.com")

            login = await client.post(
                "/api/users/login",
                json={"email": "alex@example.com", "password": "Password123!"},
            )
            self.assertEqual(login.status_code, 200)

            bad_login = await client.post(
                "/api/users/login",
                json={"email": "alex@example.com", "password": "wrongpassword"},
            )
            self.assertEqual(bad_login.status_code, 401)

    async def test_resume_crud_duplicate_and_public_preview(self) -> None:
        async with self._client() as client:
            headers = await self._register_and_get_headers(client, "jordan@example.com")

            created = await client.post("/api/resume/create", json={"title": "Backend CV"}, headers=headers)
            self.assertEqual(created.status_code, 201)
            resume_id = created.json()["resume"]["_id"]

            private_pub = await client.get(f"/api/resume/public/{resume_id}")
            self.assertEqual(private_pub.status_code, 404)

            updated = await client.put(
                "/api/resume/update",
                json={
                    "resumeId": resume_id,
                    "resumeData": {
                        "template": "modern",
                        "accent_color": "#0D9488",
                        "public": True,
                        "skills": ["Python", "Starlette", "SQLite"],
                        "personal_info": {"full_name": "Jordan Lee", "profession": "Python Engineer"},
                    },
                },
                headers=headers,
            )
            self.assertEqual(updated.status_code, 200)
            self.assertEqual(updated.json()["resume"]["template"], "modern")
            self.assertTrue(updated.json()["resume"]["public"])

            public_resp = await client.get(f"/api/resume/public/{resume_id}")
            self.assertEqual(public_resp.status_code, 200)
            self.assertNotIn("userId", public_resp.json()["resume"])

            preview_html = await client.get(f"/preview/{resume_id}")
            self.assertEqual(preview_html.status_code, 200)
            self.assertIn("Jordan Lee", preview_html.text)

            dup = await client.post(f"/api/resume/duplicate/{resume_id}", headers=headers)
            self.assertEqual(dup.status_code, 201)
            self.assertEqual(dup.json()["resume"]["title"], "Backend CV (Copy)")

            deleted = await client.delete(f"/api/resume/delete/{resume_id}", headers=headers)
            self.assertEqual(deleted.status_code, 200)

    async def test_ai_fallback_endpoints(self) -> None:
        async with self._client() as client:
            headers = await self._register_and_get_headers(client, "riley@example.com")

            sum_resp = await client.post(
                "/api/ai/enhance-pro-sum",
                json={"userContent": "experienced python developer building web APIs"},
                headers=headers,
            )
            self.assertEqual(sum_resp.status_code, 200)
            self.assertTrue(sum_resp.json()["enhancedContent"].endswith("."))

            job_resp = await client.post(
                "/api/ai/enhance-job-desc",
                json={"userContent": "built REST APIs\nimproved SQL queries", "position": "Backend Dev"},
                headers=headers,
            )
            self.assertEqual(job_resp.status_code, 200)
            self.assertIn("•", job_resp.json()["enhancedContent"])

            upload_resp = await client.post(
                "/api/ai/upload-resume",
                json={
                    "title": "Parsed CV",
                    "resumeText": "Riley Morgan\nBackend Developer\nriley@example.com\nSkills: Python, Docker, SQL",
                },
                headers=headers,
            )
            self.assertEqual(upload_resp.status_code, 201)
            parsed_resume = upload_resp.json()["resume"]
            self.assertEqual(parsed_resume["personal_info"]["email"], "riley@example.com")
            self.assertIn("Python", parsed_resume["skills"])

    async def test_dataset_generator_and_eda_pipeline(self) -> None:
        import pandas as pd
        from scripts.generate_dataset import generate_files
        import resume_builder_eda as eda

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            dataset_path, dict_path = generate_files(tmp_dir, num_rows=60, seed=7)
            df = pd.read_csv(dataset_path)
            self.assertEqual(df.shape, (60, 28))
            self.assertEqual(list(df.columns), eda.EXPECTED_COLUMNS)

            raw_df, dict_df = eda.load_inputs(dataset_path, dict_path)
            validation = eda.validate_schema(raw_df, dict_df)
            self.assertEqual(validation["missing_required_columns"], [])
            self.assertEqual(validation["dictionary_fields_missing"], [])

            cleaned, _ = eda.clean_data(raw_df)
            featured = eda.engineer_features(cleaned)
            metrics, distributions = eda.analyze_data(featured)
            self.assertEqual(metrics["records"], 60)
            self.assertEqual(metrics["columns"], 28)

            out_dir = tmp_dir / "outputs"
            charts = eda.create_visualizations(distributions, out_dir)
            eda.save_outputs(featured, metrics, validation, {"rows_before": 60, "rows_after": 60}, out_dir)
            self.assertEqual(len(charts), 6)
            self.assertTrue((out_dir / "eda_summary.json").exists())
            self.assertTrue((out_dir / "resume_dataset_processed.csv").exists())


if __name__ == "__main__":
    unittest.main()
