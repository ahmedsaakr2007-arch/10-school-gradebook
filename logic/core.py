"""Shared base of the logic tier: clock, validation, the grade engine.

Business rules (G1-G20) live next to the code that enforces them:
  G1  a section grade is the weighted average of its categories; categories without graded work are left out and the rest re-weighted
  G2  inside a category the grade is points earned / points possible (not an average of percentages)
  G3  an exempt score is ignored; an unscored assignment is not counted yet; a missing score counts as the section's missing floor (0% by default)
  G4  a late score loses late_penalty % of the points per day late, never more than late_cap %
  G5  extra credit adds points earned without adding points possible
  G6  a category can drop the lowest N scores (only when it has more than N graded items)
  G7  category weights of a section must add up to 100
  G8  the letter comes from the school grade scale (A 90, B 80, C 70, D 60)
  G9  GPA is on a 4.0 scale; weighted GPA adds 0.5 for honors and 1.0 for AP courses (only when the course grade is a D or better)
  G10 the year grade is the average of the term grades
  G11 teachers can only enter or change scores in their own sections
  G12 a score above the points possible needs an extra credit assignment (max 100% above for extra credit)
  G13 attendance codes: P present, T tardy, A absent, E excused; three tardies count as one absence
  G14 once a term is closed no score, category or assignment of that term can change
  G15 a student is at risk when a grade is below 70%, or three assignments are missing, or attendance is below 90%
  G16 honor roll: GPA 3.5 or more and no grade below C; high honors 3.8 or more
  G17 a section has limited seats; nobody enrols above capacity
  G18 a student cannot take two sections in the same period of the same term
  G19 draft (unpublished) assignments are hidden from students and parents and never counted
  G20 a report card is visible to students and parents only after the term is closed and the card is released
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Any

from data.database import Database
from logic.exceptions import ValidationError

FMT = "%Y-%m-%dT%H:%M"
DAY = "%Y-%m-%d"
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
FLAGS = ["", "late", "missing", "exempt", "incomplete", "absent"]
LEVEL_BONUS = {"standard": 0.0, "honors": 0.5, "ap": 1.0}


class Base:
    def __init__(self, db: Database):
        self.db = db
        self.fixed_now: datetime | None = None

    # ------------------------------------------------------------ clock
    def now(self) -> datetime:
        return self.fixed_now or datetime.now().replace(second=0, microsecond=0)

    def today(self) -> str:
        return self.now().strftime(DAY)

    def school_day(self) -> str:
        d = self.parse_day(self.today())
        while d.weekday() >= 5:
            d -= timedelta(days=1)
        return d.isoformat()

    def stamp(self) -> str:
        return (self.fixed_now or datetime.now()).strftime("%Y-%m-%dT%H:%M:%S")

    @staticmethod
    def parse_day(s: str) -> date:
        try:
            return datetime.strptime(str(s)[:10], DAY).date()
        except (ValueError, TypeError):
            raise ValidationError("Use a date like 2026-11-30.") from None

    def age(self, birth: str) -> int:
        b, t = self.parse_day(birth), self.parse_day(self.today())
        return t.year - b.year - ((t.month, t.day) < (b.month, b.day))

    def log(self, actor: str, action: str, detail: str = "") -> None:
        self.db.insert("activity_log", {"at": self.stamp(), "actor": actor, "action": action, "detail": detail})

    def need(self, cond: bool, message: str, rule: str | None = None) -> None:
        if not cond:
            raise ValidationError(message, rule)

    def check_email(self, email: str) -> str:
        email = (email or "").strip().lower()
        self.need(bool(EMAIL_RE.match(email)), "Enter a valid email address.")
        return email

    # ------------------------------------------------------------ lookups
    def setting(self, key: str, default: str = "") -> str:
        return str(self.db.value("SELECT value FROM settings WHERE key = ?", [key], default))

    def grade_formula(self, section_id: int) -> str:
        """How the class grade is worked out: weighted by category, or total points. Set in one place, the grade setup."""
        f = self.setting(f"formula:{section_id}", "weighted")
        return f if f in ("weighted", "points") else "weighted"

    def current_term(self) -> dict[str, Any]:
        t = self.db.row("SELECT * FROM terms WHERE start_day <= ? AND end_day >= ? ORDER BY start_day DESC", [self.today(), self.today()])
        t = t or self.db.row("SELECT * FROM terms WHERE closed = 0 ORDER BY start_day") or self.db.row("SELECT * FROM terms ORDER BY start_day DESC")
        assert t is not None
        return t

    def teacher_name(self, teacher_id: int | None) -> str:
        return str(self.db.value("SELECT name FROM teachers WHERE id = ?", [teacher_id], "System"))

    def scale(self) -> list[dict[str, Any]]:
        return self.db.rows("SELECT * FROM grade_scale ORDER BY min_pct DESC")

    def letter(self, pct: float | None) -> str:
        if pct is None:
            return "-"
        for s in self.scale():
            if pct + 1e-9 >= s["min_pct"]:
                return str(s["letter"])
        return "F"

    def gpa_points(self, pct: float | None) -> float:
        if pct is None:
            return 0.0
        for s in self.scale():
            if pct + 1e-9 >= s["min_pct"]:
                return float(s["gpa"])
        return 0.0

    def section(self, section_id: int) -> dict[str, Any]:
        s = self.db.row("SELECT s.*, c.name AS course, c.code, c.subject, c.grade_level, c.level, c.credits, c.color, t.name AS teacher, p.name AS period, p.start_time, p.end_time, r.name AS room, tm.name AS term, tm.closed AS term_closed FROM sections s JOIN courses c ON c.id = s.course_id JOIN teachers t ON t.id = s.teacher_id JOIN periods p ON p.id = s.period_id LEFT JOIN rooms r ON r.id = s.room_id JOIN terms tm ON tm.id = s.term_id WHERE s.id = ?", [section_id])
        self.need(s is not None, "That class does not exist.")
        assert s is not None
        return s

    def student(self, student_id: int) -> dict[str, Any]:
        s = self.db.row("SELECT * FROM students WHERE id = ?", [student_id])
        self.need(s is not None, "That student does not exist.")
        assert s is not None
        return s

    # ------------------------------------------------------------ the grade engine (G1-G6, G19)
    def item_percent(self, a: dict[str, Any], sc: dict[str, Any] | None, sec: dict[str, Any]) -> tuple[float, float] | None:
        """Return (earned, possible) of one assignment for one student, or None when it does not count (G3, G19)."""
        if not a["published"] or sc is None:
            return None
        flag = sc["flag"]
        if flag == "exempt":
            return None
        if flag == "missing":
            if sec["missing_floor"] < 0:
                return None
            return (a["points"] * sec["missing_floor"] / 100.0, 0.0 if a["extra_credit"] else a["points"])
        if sc["points"] is None:
            return None
        earned = float(sc["points"])
        if flag == "late" and sc["days_late"] > 0:
            cut = min(sec["late_cap"], sec["late_penalty"] * sc["days_late"])
            earned = earned * (1 - cut / 100.0)
        return (earned, 0.0 if a["extra_credit"] else float(a["points"]))

    def compute(self, student_id: int, section_id: int, with_items: bool = False) -> dict[str, Any]:
        sec = self.section(section_id)
        cats = self.db.rows("SELECT * FROM categories WHERE section_id = ? ORDER BY id", [section_id])
        asg = self.db.rows("SELECT * FROM assignments WHERE section_id = ? ORDER BY due_day, id", [section_id])
        scs = {r["assignment_id"]: r for r in self.db.rows("SELECT s.* FROM scores s JOIN assignments a ON a.id = s.assignment_id WHERE a.section_id = ? AND s.student_id = ?", [section_id, student_id])}
        out_cats: list[dict[str, Any]] = []
        total_w = used_w = weighted = 0.0
        pt_earned = pt_poss = 0.0
        items: list[dict[str, Any]] = []
        counts = {"missing": 0, "late": 0, "graded": 0}
        for c in cats:
            rows = []
            for a in asg:
                if a["category_id"] != c["id"]:
                    continue
                sc = scs.get(a["id"])
                ep = self.item_percent(a, sc, sec)
                pct = None if ep is None else (100.0 * ep[0] / (ep[1] or a["points"]) if (ep[1] or a["points"]) else None)
                rows.append({"a": a, "sc": sc, "ep": ep, "pct": pct, "dropped": False})
                if sc is not None and a["published"]:
                    counts["missing"] += 1 if sc["flag"] == "missing" else 0
                    counts["late"] += 1 if sc["flag"] == "late" else 0
                    counts["graded"] += 1 if ep is not None else 0
            counted = [r for r in rows if r["ep"] is not None and not r["a"]["extra_credit"]]
            if c["drop_lowest"] and len(counted) > c["drop_lowest"]:
                for r in sorted(counted, key=lambda r: (r["pct"] or 0, r["a"]["id"]))[: c["drop_lowest"]]:
                    r["dropped"] = True
            live = [r for r in rows if r["ep"] is not None and not r["dropped"]]
            earned = sum(r["ep"][0] for r in live)
            poss = sum(r["ep"][1] for r in live)
            cpct = round(100.0 * earned / poss, 2) if poss else None
            pt_earned += earned
            pt_poss += poss
            total_w += c["weight"]
            if cpct is not None:
                used_w += c["weight"]
                weighted += cpct * c["weight"]
            out_cats.append({"id": c["id"], "name": c["name"], "weight": c["weight"], "color": c["color"], "earned": round(earned, 2), "possible": round(poss, 2), "pct": cpct, "items": len(live), "dropped": sum(1 for r in rows if r["dropped"]), "drop_lowest": c["drop_lowest"]})
            for r in rows:
                items.append({"id": r["a"]["id"], "title": r["a"]["title"], "category": c["name"], "color": c["color"], "due_day": r["a"]["due_day"], "points": r["a"]["points"], "extra_credit": r["a"]["extra_credit"],
                              "score": None if r["sc"] is None else r["sc"]["points"], "flag": "" if r["sc"] is None else r["sc"]["flag"], "days_late": 0 if r["sc"] is None else r["sc"]["days_late"],
                              "comment": "" if r["sc"] is None else r["sc"]["comment"], "pct": None if r["pct"] is None else round(r["pct"], 1), "dropped": r["dropped"], "published": r["a"]["published"]})
        formula = self.grade_formula(section_id)
        if formula == "points" and pt_poss:
            pct = round(100.0 * pt_earned / pt_poss, 2)
        else:
            pct = round(weighted / used_w, 2) if used_w else None
        enr = self.db.row("SELECT override_pct, override_note FROM enrollments WHERE student_id = ? AND section_id = ?", [student_id, section_id]) or {}
        calc = pct
        if enr.get("override_pct") is not None:
            pct = float(enr["override_pct"])
        res: dict[str, Any] = {"section_id": section_id, "course": sec["course"], "code": sec["code"], "color": sec["color"], "level": sec["level"], "credits": sec["credits"], "teacher": sec["teacher"], "period": sec["period"],
                               "pct": pct, "calculated": calc, "formula": formula, "letter": self.letter(pct), "gpa": self.gpa_points(pct), "categories": out_cats, "missing": counts["missing"], "late": counts["late"], "graded": counts["graded"],
                               "override": enr.get("override_pct"), "override_note": enr.get("override_note", ""), "weights_ok": abs(total_w - 100) < 0.01}
        if with_items:
            res["items"] = sorted(items, key=lambda x: (x["due_day"], x["id"]), reverse=True)
        return res

    def weighted_points(self, level: str, pct: float | None) -> float:
        base = self.gpa_points(pct)
        return base + (LEVEL_BONUS.get(level, 0.0) if base >= 1.0 else 0.0)   # G9

    def gpa_of(self, lines: list[dict[str, Any]]) -> tuple[float, float]:
        graded = [x for x in lines if x["pct"] is not None]
        cr = sum(x["credits"] for x in graded)
        if not cr:
            return 0.0, 0.0
        return (round(sum(x["gpa"] * x["credits"] for x in graded) / cr, 2),
                round(sum(self.weighted_points(x["level"], x["pct"]) * x["credits"] for x in graded) / cr, 2))
