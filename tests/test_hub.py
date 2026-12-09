"""Tests for the ClassBook rules G1-G20 (logic tier, real SQLite database)."""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.database import Database  # noqa: E402
from data.seed import seed  # noqa: E402
from logic.exceptions import ValidationError  # noqa: E402
from logic.hub import ClassBookHub  # noqa: E402

_PATH = os.path.join(tempfile.gettempdir(), "cb_test_base.db")


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if os.path.exists(_PATH):
            os.remove(_PATH)
        seed(_PATH)

    def setUp(self) -> None:
        self.copy = _PATH + ".work"
        with open(_PATH, "rb") as a, open(self.copy, "wb") as b:
            b.write(a.read())
        self.db = Database(self.copy)
        self.db.connect()
        self.hub = ClassBookHub(self.db)
        self.term = self.hub.current_term()
        # a clean section: our own category set and students so the maths is exact
        self.sec = self.db.row("SELECT * FROM sections WHERE term_id = ? ORDER BY id LIMIT 1", [self.term["id"]]) or {}
        self.teacher = self.sec["teacher_id"]
        self.sid = self.sec["id"]
        self.students = [r["student_id"] for r in self.db.rows("SELECT student_id FROM enrollments WHERE section_id = ?", [self.sid])]
        self.db.run("DELETE FROM scores WHERE assignment_id IN (SELECT id FROM assignments WHERE section_id = ?)", [self.sid])
        self.db.run("DELETE FROM assignments WHERE section_id = ?", [self.sid])
        self.db.run("DELETE FROM categories WHERE section_id = ?", [self.sid])
        self.cat = {n: self.db.insert("categories", {"section_id": self.sid, "name": n, "weight": w, "drop_lowest": d, "color": "#00B6EF"}) for n, w, d in [("HW", 40, 0), ("Tests", 60, 0)]}
        self.s1 = self.students[0]

    def tearDown(self) -> None:
        self.db.close()
        os.remove(self.copy)

    def asg(self, cat: str, pts: float = 10, extra: bool = False, due: str | None = None, published: bool = True) -> int:
        return self.hub.save_assignment(self.teacher, self.sid, {"title": "Work " + cat, "category_id": self.cat[cat], "due_day": due or self.today_in_term(), "points": pts, "extra_credit": extra, "published": published})

    def today_in_term(self) -> str:
        return self.hub.today()

    def grade(self, student: int | None = None) -> dict:
        return self.hub.compute(student or self.s1, self.sid)

    def score(self, a: int, pts, flag: str = "", late: int = 0, student: int | None = None):
        return self.hub.set_score(self.teacher, a, student or self.s1, pts, flag, late)


class TestGradeMaths(Base):
    def test_g1_weighted_and_g2_points(self) -> None:
        h1, h2, t = self.asg("HW", 10), self.asg("HW", 30), self.asg("Tests", 100)
        self.score(h1, 10); self.score(h2, 15); self.score(t, 90)
        g = self.grade()
        self.assertAlmostEqual(g["categories"][0]["pct"], 62.5)       # 25 of 40 points, not an average of 100% and 50%
        self.assertAlmostEqual(g["pct"], 0.4 * 62.5 + 0.6 * 90)

    def test_g1_empty_category_is_reweighted(self) -> None:
        h = self.asg("HW", 10)
        self.score(h, 8)
        self.assertAlmostEqual(self.grade()["pct"], 80.0)

    def test_g3_exempt_missing_and_ungraded(self) -> None:
        a, b, c, d = self.asg("HW"), self.asg("HW"), self.asg("HW"), self.asg("HW")
        self.score(a, 10); self.score(b, None, "exempt"); self.score(c, None, "missing")
        g = self.grade()
        self.assertAlmostEqual(g["pct"], 50.0)                         # 10 of 20: exempt ignored, missing = 0, d not graded yet
        self.assertEqual(g["missing"], 1)
        self.db.run("UPDATE sections SET missing_floor = 50 WHERE id = ?", [self.sid])
        self.assertAlmostEqual(self.grade()["pct"], (10 + 5) / 20 * 100)
        del d

    def test_g4_late_penalty_and_cap(self) -> None:
        a = self.asg("HW", 100)
        self.score(a, 80, "late", 2)
        self.assertAlmostEqual(self.grade()["pct"], 64.0)              # 10 % per day
        self.score(a, 80, "late", 9)
        self.assertAlmostEqual(self.grade()["pct"], 40.0)              # capped at 50 %

    def test_grade_setup_sets_the_formula_in_one_place(self) -> None:
        h1, t = self.asg("HW", 10), self.asg("Tests", 100)
        self.score(h1, 10); self.score(t, 50)
        self.assertEqual(self.hub.grade_setup(self.sid)["formula"], "weighted")
        self.assertAlmostEqual(self.grade()["pct"], round(0.4 * 100 + 0.6 * 50, 2))
        self.hub.save_grade_setup(self.teacher, self.sid, {"formula": "points", "missing_floor": 0, "late_penalty": 10, "late_cap": 50})
        self.assertAlmostEqual(self.grade()["pct"], round(60.0 / 110 * 100, 2))          # total points
        h2 = self.asg("HW", 10)
        self.score(h2, None, "missing")
        self.assertAlmostEqual(self.grade()["pct"], round(60.0 / 120 * 100, 2))          # missing counts as zero
        self.hub.save_grade_setup(self.teacher, self.sid, {"formula": "weighted", "missing_floor": -1, "late_penalty": 10, "late_cap": 50})
        self.assertAlmostEqual(self.grade()["pct"], round(0.4 * 100 + 0.6 * 50, 2))      # missing left out of the total
        with self.assertRaises(ValidationError):
            self.hub.save_grade_setup(self.teacher, self.sid, {"formula": "nonsense", "missing_floor": 0})
        with self.assertRaises(ValidationError):
            self.hub.save_grade_setup(self.teacher, self.sid, {"formula": "weighted", "missing_floor": 0, "late_penalty": 20, "late_cap": 10})

    def test_report_lists_every_assignment_and_category(self) -> None:
        h1, t = self.asg("HW", 10), self.asg("Tests", 100)
        self.score(h1, 7); self.score(t, 80)
        r = self.hub.report(self.s1, self.sid)
        self.assertEqual(r["student"]["id"], self.s1)
        self.assertEqual(len(r["items"]), 2)
        self.assertEqual(len(r["categories"]), 2)
        self.assertAlmostEqual(r["pct"], round(0.4 * 70 + 0.6 * 80, 2))
        self.assertEqual(r["formula"], "weighted")

    def test_g5_extra_credit(self) -> None:
        a, x = self.asg("HW", 10), self.asg("HW", 5, extra=True)
        self.score(a, 10); self.score(x, 4)
        self.assertAlmostEqual(self.grade()["pct"], 140.0)

    def test_g6_drop_lowest(self) -> None:
        self.db.run("UPDATE categories SET drop_lowest = 1 WHERE id = ?", [self.cat["HW"]])
        ids = [self.asg("HW") for _ in range(3)]
        for a, p in zip(ids, (10, 9, 2)):
            self.score(a, p)
        self.assertAlmostEqual(self.grade()["pct"], 95.0)
        self.assertEqual(self.grade()["categories"][0]["dropped"], 1)

    def test_g7_weights_must_total_100_flag(self) -> None:
        self.assertTrue(self.grade()["weights_ok"])
        self.hub.save_category(self.teacher, self.sid, {"name": "Bonus", "weight": 10})
        self.assertFalse(self.grade()["weights_ok"])
        with self.assertRaises(ValidationError):
            self.hub.save_category(self.teacher, self.sid, {"name": "Bad", "weight": 0})

    def test_g8_letters_and_g9_gpa(self) -> None:
        self.assertEqual([self.hub.letter(x) for x in (95, 90, 89.9, 80, 70, 60, 59)], ["A", "A", "B", "B", "C", "D", "F"])
        lines = [{"pct": 95, "gpa": 4.0, "credits": 1, "level": "ap"}, {"pct": 85, "gpa": 3.0, "credits": 1, "level": "honors"}, {"pct": 50, "gpa": 0.0, "credits": 1, "level": "ap"}]
        gpa, wgpa = self.hub.gpa_of(lines)
        self.assertAlmostEqual(gpa, 2.33)
        self.assertAlmostEqual(wgpa, round((5.0 + 3.5 + 0.0) / 3, 2))   # no bonus on a failed AP course

    def test_g10_report_card_average_and_g16_honor(self) -> None:
        cards = self.db.value("SELECT COUNT(*) FROM report_cards")
        self.assertEqual(cards, 168)
        roll = self.hub.honor_roll()
        self.assertTrue(all(r["gpa"] >= 3.5 for r in roll))
        for r in roll:
            st = self.hub.cards(r["id"], False)[0]
            self.assertTrue(all(x["pct"] >= 70 for x in st["lines"]))

    def test_g19_drafts_are_hidden(self) -> None:
        a = self.asg("HW", 10, published=False)
        self.score(a, 1)
        self.assertIsNone(self.grade()["pct"])
        self.assertEqual(self.hub.course_detail(self.s1, self.sid)["items"], [])
        self.hub.publish(self.teacher, a, True)
        self.assertAlmostEqual(self.grade()["pct"], 10.0)


class TestPermissions(Base):
    def test_g11_only_own_teacher(self) -> None:
        a = self.asg("HW")
        other = self.db.value("SELECT id FROM teachers WHERE role = 'teacher' AND id != ? LIMIT 1", [self.teacher])
        with self.assertRaises(ValidationError) as cx:
            self.hub.set_score(other, a, self.s1, 5)
        self.assertEqual(cx.exception.rule, "G11")
        admin = self.db.value("SELECT id FROM teachers WHERE role = 'admin' LIMIT 1")
        self.hub.set_score(admin, a, self.s1, 5)                         # the principal may

    def test_g12_score_limits(self) -> None:
        a = self.asg("HW", 10)
        with self.assertRaises(ValidationError) as cx:
            self.score(a, 11)
        self.assertEqual(cx.exception.rule, "G12")
        with self.assertRaises(ValidationError):
            self.score(a, -1)
        x = self.asg("HW", 10, extra=True)
        self.score(x, 12)
        with self.assertRaises(ValidationError):
            self.score(x, 21)

    def test_g14_closed_terms_are_frozen(self) -> None:
        a = self.asg("HW")
        self.score(a, 5)
        self.db.run("UPDATE terms SET closed = 1 WHERE id = ?", [self.term["id"]])
        with self.assertRaises(ValidationError) as cx:
            self.score(a, 6)
        self.assertEqual(cx.exception.rule, "G14")
        with self.assertRaises(ValidationError):
            self.asg("HW")
        with self.assertRaises(ValidationError):
            self.hub.save_category(self.teacher, self.sid, {"name": "More", "weight": 5})

    def test_assignment_inside_term(self) -> None:
        with self.assertRaises(ValidationError):
            self.asg("HW", due="2020-01-01")

    def test_bulk_helpers(self) -> None:
        a = self.asg("HW", 10)
        self.score(a, 7)
        n = self.hub.bulk(self.teacher, a, "missing")
        self.assertEqual(n, len(self.students) - 1)
        self.assertEqual(self.grade(self.students[1])["missing"], 1)

    def test_override_needs_reason(self) -> None:
        with self.assertRaises(ValidationError):
            self.hub.override(self.teacher, self.s1, self.sid, 88, "x")
        r = self.hub.override(self.teacher, self.s1, self.sid, 88, "Final project redone")
        self.assertEqual(r["pct"], 88)
        self.assertEqual(self.hub.override(self.teacher, self.s1, self.sid, None, "")["override"], None)


class TestEnrolmentAndAttendance(Base):
    def test_g17_capacity_and_g18_clash(self) -> None:
        sec = self.hub.section(self.sid)
        new = self.hub.save_student({"name": "Test Student", "birth": "2012-05-05", "sex": "F", "grade_level": sec["grade_level"], "email": "t.student@example.com"})
        self.db.run("UPDATE sections SET capacity = ? WHERE id = ?", [len(self.students), self.sid])
        with self.assertRaises(ValidationError) as cx:
            self.hub.enroll(new, self.sid)
        self.assertEqual(cx.exception.rule, "G17")
        self.db.run("UPDATE sections SET capacity = 28 WHERE id = ?", [self.sid])
        self.hub.enroll(new, self.sid)
        twin = self.db.value("SELECT id FROM sections WHERE term_id = ? AND period_id = ? AND id != ? LIMIT 1", [sec["term_id"], sec["period_id"], self.sid])
        with self.assertRaises(ValidationError) as cx2:
            self.hub.enroll(new, twin)
        self.assertEqual(cx2.exception.rule, "G18")

    def test_g13_attendance_codes_and_rates(self) -> None:
        s = self.s1
        self.db.run("DELETE FROM attendance WHERE student_id = ?", [s])
        for i in range(10):
            self.db.insert("attendance", {"student_id": s, "day": f"2026-10-{i + 1:02d}", "period_id": None, "status": "T" if i < 3 else "P", "note": ""})
        r = self.hub.attendance_rate(s)
        self.assertEqual(r["tardy"], 3)
        self.assertAlmostEqual(r["rate"], 90.0)                          # 3 tardies = 1 absence
        with self.assertRaises(ValidationError):
            self.hub.mark(s, self.hub.today(), "Z")
        with self.assertRaises(ValidationError):
            self.hub.mark(s, "2099-01-01", "P")

    def test_g15_at_risk(self) -> None:
        a = self.asg("HW", 10)
        self.score(a, 2)
        reasons = self.hub.standing(self.s1)["reasons"]
        self.assertTrue(any("below 70" in x for x in reasons))

    def test_g20_report_cards_released_only_after_close(self) -> None:
        with self.assertRaises(ValidationError) as cx:
            self.hub.release_cards(self.term["id"])
        self.assertEqual(cx.exception.rule, "G20")
        self.hub.close_term(self.term["id"])
        self.assertEqual(self.hub.cards(self.s1, True)[0]["term"], "Quarter 1")   # nothing from this term yet
        self.assertEqual(len([c for c in self.hub.cards(self.s1, True) if c["term"] == self.term["name"]]), 0)
        self.hub.release_cards(self.term["id"])
        self.assertEqual(self.hub.cards(self.s1, True)[0]["term"], self.term["name"])


class TestExtras(Base):
    def test_conferences_and_messages(self) -> None:
        day = self.hub.conference_days()[0]
        self.hub.book_conference(self.s1, self.teacher, day, "16:45")
        with self.assertRaises(ValidationError):
            self.hub.book_conference(self.students[1], self.teacher, day, "16:45")
        self.assertFalse([x for x in self.hub.conference_slots(self.teacher, day) if x["slot"] == "16:45"][0]["free"])
        self.hub.send_message(self.s1, self.teacher, "guardian", "Hello")
        self.assertGreaterEqual(self.hub.inbox(self.teacher)[0]["unread"], 1)

    def test_mastery_and_dashboard(self) -> None:
        s = self.db.row("SELECT * FROM standards LIMIT 1")
        assert s is not None
        self.assertEqual(len(self.hub.dashboard()["distribution"]), 5)
        self.assertGreater(len(self.hub.reports()["courses"]), 10)

    def test_scale_validation(self) -> None:
        with self.assertRaises(ValidationError):
            self.hub.save_scale([{"letter": "A", "min_pct": 80}, {"letter": "B", "min_pct": 90}, {"letter": "C", "min_pct": 70}])


if __name__ == "__main__":
    unittest.main()
