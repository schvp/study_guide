import re
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

import guide
from app import create_app


class GuideTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.database = str(Path(directory.name) / "course.db")
        self.config = dict(TESTING=True, DATABASE=self.database, SECRET_KEY="guide-test")
        self.client = create_app(self.config).test_client()

    def test_public_edition_has_practice_and_no_graded_labs(self):
        for number, chapter in guide.public_guide().items():
            page = self.client.get(f"/guide/{number}")
            self.assertEqual(page.status_code, 200)
            self.assertIn(chapter["title"].encode(), page.data)
            self.assertIn(b'class="guide-table"', page.data)
            self.assertEqual(page.data.count(b"<fieldset data-answer="), 3)
            self.assertNotIn(b"/api/exercises", page.data)
            self.assertNotIn(b"data-laboratory-start", page.data)
            for task in guide.PRACTICE[number]:
                if task["options"]:
                    self.assertIn(task["answer"], task["options"])
                else:
                    self.assertIsInstance(task["answer"], int)
        self.assertEqual(self.client.get("/guide/900").status_code, 404)
        self.assertEqual(self.client.get("/course/1").status_code, 401)

    def test_pdf_is_downloadable_a4_with_at_least_twenty_pages(self):
        with self.client.get("/guide.pdf") as response:
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.mimetype, "application/pdf")
            self.assertIn("attachment", response.headers["Content-Disposition"])
            data = response.get_data()
            pages = re.findall(rb"/Type\s*/Page\b", data)
            self.assertGreaterEqual(len(pages), 20)
            self.assertEqual(len(re.findall(rb"/MediaBox\s*\[\s*0 0 595\.27\d* 841\.88\d*", data)), len(pages))

    def test_exam_checks_answers_and_rejects_missing_or_invalid_values(self):
        page = self.client.get("/exam")
        self.assertEqual(page.status_code, 200)
        self.assertNotIn(guide.REVIEW[0][-1].encode(), page.data)
        token = re.search(rb'name="csrf_token" value="([^"]+)"', page.data).group(1).decode()
        answers = {f"q{i}": str(q[2]) for i, q in enumerate(guide.REVIEW, 1)}
        self.assertEqual(self.client.post("/exam", data=answers).status_code, 400)
        self.assertEqual(self.client.post("/exam", data={"csrf_token": token}).status_code, 400)
        answers["csrf_token"] = token
        self.assertIn("Верно 8 из 8".encode(), self.client.post("/exam", data=answers).data)
        answers["q1"] = "1"
        result = self.client.post("/exam", data=answers)
        self.assertIn("Верно 7 из 8".encode(), result.data)
        self.assertIn(guide.REVIEW[0][-1].encode(), result.data)
        answers["q2"] = "-1"
        self.assertEqual(self.client.post("/exam", data=answers).status_code, 400)

    def test_upgrade_preserves_teacher_text_and_private_content(self):
        with closing(sqlite3.connect(self.database)) as db:
            db.execute("UPDATE courses SET title = 'Схемотехника цифровых систем'")
            db.execute("UPDATE chapters SET content = 'Teacher version', status = 'draft' WHERE id = 1")
            db.commit()
        client = create_app(self.config).test_client()
        with closing(sqlite3.connect(self.database)) as db:
            self.assertEqual(db.execute("SELECT title FROM courses").fetchone()[0], guide.TITLE)
            self.assertEqual(db.execute("SELECT content FROM chapters WHERE id = 1").fetchone()[0], "Teacher version")
        self.assertNotIn(b"Teacher version", client.get("/guide/1").data)
        self.assertEqual(client.get("/course/1").status_code, 404)

    def test_simulator_and_entry_points(self):
        for path in ("/", "/laboratory", "/guide/8"):
            self.assertIn(b'href="/simulator"', self.client.get(path).data)
        self.assertIn(b"/static/cpu.js", self.client.get("/simulator").data)
        self.assertIn(b"/guide/8#practice", self.client.get("/testing").data)

    def test_interactive_hints_follow_solution_setting(self):
        config = self.client.application.config
        config["SHOW_SOLUTIONS"] = True
        with closing(sqlite3.connect(self.database)) as db:
            user_id = db.execute("SELECT id FROM users WHERE username = 'test'").fetchone()[0]
            db.execute(
                "INSERT INTO chapter_progress (user_id, chapter_id, completed) "
                "SELECT ?, id, 1 FROM chapters WHERE id < 8", (user_id,)
            )
            db.commit()
        with self.client.session_transaction() as session:
            session["user_id"] = user_id
        for n in range(1, 9):
            page = self.client.get(f"/course/{n}?repeat=1").get_data(as_text=True)
            lab = page.split('id="lab">', 1)[1]
            self.assertEqual(lab.count('class="hint-answer"'), 1)
            self.assertIn('class="hint-reason"', lab)
        self.assertIn(b"data-cpu-hint", self.client.get("/simulator").data)
        self.assertIn(b"data-bench-hint", self.client.get("/").data)
        self.assertEqual(self.client.get("/guide/1").data.count(b"hint-answer"), 3)
        config["SHOW_SOLUTIONS"] = False
        for path in ("/", "/simulator", "/guide/1", "/course/8"):
            self.assertNotIn(b"hint-answer", self.client.get(path).data)
        self.assertIn(b"data-memory-hint", self.client.get("/course/8").data)
