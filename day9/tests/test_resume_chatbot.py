from __future__ import annotations

import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.error import URLError

import chromadb

from resume_chatbot import (
    ResumePdfError,
    ResumeStore,
    extract_candidate_name,
    format_answer,
    generate_answer,
)


class ResumeStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store = ResumeStore(
            Path(self.temp_dir.name) / "chroma",
            collection_name=f"test_{uuid.uuid4().hex}",
            client=chromadb.EphemeralClient(),
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_search_returns_the_best_matching_resume(self) -> None:
        self.store.upsert_text(
            "cloud.pdf",
            "Asha Rao. Cloud engineer with AWS, Kubernetes, Docker and Terraform experience.",
            "Asha Rao",
        )
        self.store.upsert_text(
            "writer.pdf",
            "Maya Das. Technical writer creating user manuals and API documentation.",
            "Maya Das",
        )

        matches = self.store.search("AWS Kubernetes cloud engineer", top_k=2)

        self.assertEqual(matches[0]["candidate_name"], "Asha Rao")
        self.assertEqual(matches[0]["file_name"], "cloud.pdf")
        self.assertGreater(matches[0]["score"], 0)

    def test_replacing_resume_removes_obsolete_chunks(self) -> None:
        self.store.upsert_text(
            "candidate.pdf",
            "Asha Rao is an experienced Java developer. " * 100,
            "Asha Rao",
        )
        self.store.upsert_text(
            "candidate.pdf",
            "Asha Rao is a product designer specializing in Figma.",
            "Asha Rao",
        )

        self.assertEqual(len(self.store.list_resumes()), 1)
        self.assertEqual(self.store.search("Figma product designer")[0]["candidate_name"], "Asha Rao")
        self.assertEqual(self.store.search("Java developer"), [])

    def test_delete_removes_resume_and_embeddings(self) -> None:
        self.store.upsert_text("candidate.pdf", "Asha Rao works with Python.", "Asha Rao")

        self.assertTrue(self.store.delete_resume("candidate.pdf"))
        self.assertFalse(self.store.delete_resume("candidate.pdf"))
        self.assertEqual(self.store.list_resumes(), [])

    def test_empty_search_and_resume_text_are_reported(self) -> None:
        with self.assertRaises(ValueError):
            self.store.search("  ")
        with self.assertRaises(ResumePdfError):
            self.store.upsert_text("empty.pdf", " ")

    def test_candidate_name_is_extracted_from_resume_header(self) -> None:
        text = "Okay, resume content for Divya Verma: Divya Verma divya@example.com | +91-123"

        self.assertEqual(extract_candidate_name(text, "unknown"), "Divya Verma")
        self.assertEqual(
            extract_candidate_name(
                "Anjali Joshi Pune, Maharashtra | anjali@example.com",
                "unknown",
            ),
            "Anjali Joshi",
        )

    def test_answer_cites_evidence_or_reports_no_match(self) -> None:
        self.assertIn(
            "couldn't find",
            format_answer("unrelated question", []).casefold(),
        )
        answer = format_answer(
            "Who knows SQL?",
            [
                {
                    "candidate_name": "Asha Rao",
                    "file_name": "asha.pdf",
                    "score": 0.8,
                    "excerpt": "Asha has five years of SQL experience.",
                }
            ],
        )
        self.assertIn("asha.pdf", answer)
        self.assertIn("SQL experience", answer)

    def test_local_model_uses_retrieved_context(self) -> None:
        response = MagicMock()
        response.__enter__.return_value.read.return_value = (
            b'{"message":{"content":"Asha Rao has SQL experience (asha.pdf)."}}'
        )
        match = {
            "candidate_name": "Asha Rao",
            "file_name": "asha.pdf",
            "score": 0.8,
            "excerpt": "Asha has five years of SQL experience.",
        }
        with patch("resume_chatbot.urlopen", return_value=response) as mocked_urlopen:
            answer, warning = generate_answer("Who knows SQL?", [match], "test-model")

        self.assertIn("asha.pdf", answer)
        self.assertIsNone(warning)
        self.assertTrue(mocked_urlopen.call_args.args[0].full_url.startswith("http://localhost:"))

    def test_local_model_failure_is_visible_and_keeps_evidence_answer(self) -> None:
        match = {
            "candidate_name": "Asha Rao",
            "file_name": "asha.pdf",
            "score": 0.8,
            "excerpt": "Asha has five years of SQL experience.",
        }
        with patch("resume_chatbot.urlopen", side_effect=URLError("offline")):
            answer, warning = generate_answer("Who knows SQL?", [match], "test-model")

        self.assertIn("asha.pdf", answer)
        self.assertIn("unavailable", warning)


if __name__ == "__main__":
    unittest.main()
