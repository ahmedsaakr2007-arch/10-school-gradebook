"""Gradebook logic: sections, the grade grid, assignments, categories, scores, overrides and mastery."""

from __future__ import annotations

from typing import Any

from logic.core import FLAGS, Base

CAT_COLORS = ["#00B6EF", "#F06A32", "#8952A1", "#00AE91", "#F4B41D", "#CC2256", "#2D7EC2"]


class Gradebook(Base):
    # ------------------------------------------------------------ permissions
    def is_admin(self, teacher_id: int) -> bool:
        return bool(self.db.value("SELECT 1 FROM teachers WHERE id = ? AND role = 'admin'", [teacher_id], 0))

    def can_edit(self, teacher_id: int, section_id: int) -> dict[str, Any]:
        sec = self.section(section_id)
        self.need(sec["teacher_id"] == teacher_id or self.is_admin(teacher_id), "Only the teacher of this class can change its grades.", "G11")
        self.need(not sec["term_closed"], "This term is closed. Grades can no longer change.", "G14")
        return sec

    # ------------------------------------------------------------ sections
    def sections(self, teacher_id: int = 0, term_id: int = 0) -> list[dict[str, Any]]:
        sql = "SELECT s.id FROM sections s WHERE 1 = 1"
        args: list[Any] = []
        if teacher_id:
            sql += " AND s.teacher_id = ?"; args.append(teacher_id)
        if term_id:
            sql += " AND s.term_id = ?"; args.append(term_id)
        out = []
        for r in self.db.rows(sql + " ORDER BY s.term_id DESC, s.period_id, s.id", args):
            sec = self.section(r["id"])
            ids = [e["student_id"] for e in self.db.rows("SELECT student_id FROM enrollments WHERE section_id = ? AND status = 'enrolled'", [sec["id"]])]
            pcts = [p for p in (self.compute(i, sec["id"])["pct"] for i in ids) if p is not None]
            sec["students"] = len(ids)
            sec["average"] = round(sum(pcts) / len(pcts), 1) if pcts else None
            sec["failing"] = sum(1 for p in pcts if p < 60)
            sec["to_grade"] = self.db.value("SELECT COUNT(*) FROM assignments a JOIN enrollments e ON e.section_id = a.section_id AND e.status = 'enrolled' LEFT JOIN scores s ON s.assignment_id = a.id AND s.student_id = e.student_id WHERE a.section_id = ? AND a.published = 1 AND a.due_day <= ? AND s.id IS NULL", [sec["id"], self.today()])
            out.append(sec)
        return out

    def gradebook(self, section_id: int) -> dict[str, Any]:
        """The spreadsheet: one row per student, one column per assignment (like PowerSchool's Scoresheet)."""
        sec = self.section(section_id)
        cats = self.db.rows("SELECT * FROM categories WHERE section_id = ? ORDER BY id", [section_id])
        asg = self.db.rows("SELECT a.*, c.name AS category, c.color FROM assignments a JOIN categories c ON c.id = a.category_id WHERE a.section_id = ? ORDER BY a.due_day, a.id", [section_id])
        studs = self.db.rows("SELECT st.id, st.name, st.code, st.grade_level FROM enrollments e JOIN students st ON st.id = e.student_id WHERE e.section_id = ? AND e.status = 'enrolled' ORDER BY st.name", [section_id])
        scs = {(r["assignment_id"], r["student_id"]): r for r in self.db.rows("SELECT s.* FROM scores s JOIN assignments a ON a.id = s.assignment_id WHERE a.section_id = ?", [section_id])}
        rows = []
        for st in studs:
            g = self.compute(st["id"], section_id)
            cells = {}
            for a in asg:
                sc = scs.get((a["id"], st["id"]))
                if sc:
                    cells[str(a["id"])] = {"p": sc["points"], "f": sc["flag"], "d": sc["days_late"], "c": sc["comment"]}
            rows.append({"student": st, "pct": g["pct"], "letter": g["letter"], "missing": g["missing"], "cells": cells, "cats": {c["id"]: c["pct"] for c in g["categories"]}})
        stats = []
        for a in asg:
            vals = [100.0 * r["cells"][str(a["id"])]["p"] / a["points"] for r in rows if str(a["id"]) in r["cells"] and r["cells"][str(a["id"])]["p"] is not None and r["cells"][str(a["id"])]["f"] != "exempt"]
            stats.append({"id": a["id"], "average": round(sum(vals) / len(vals), 1) if vals else None, "graded": len(vals), "low": round(min(vals), 1) if vals else None, "high": round(max(vals), 1) if vals else None})
        return {"section": sec, "categories": cats, "assignments": asg, "rows": rows, "stats": stats, "weights_total": sum(c["weight"] for c in cats), "scale": self.scale()}

    # ------------------------------------------------------------ categories (G7)
    def save_category(self, teacher_id: int, section_id: int, b: dict[str, Any], category_id: int | None = None) -> int:
        self.can_edit(teacher_id, section_id)
        name = str(b.get("name", "")).strip()
        self.need(len(name) >= 2, "Name the category.")
        weight = float(b.get("weight") or 0)
        self.need(0 < weight <= 100, "The weight must be between 1 and 100.")
        drop = int(b.get("drop_lowest") or 0)
        self.need(0 <= drop <= 5, "Drop 0 to 5 lowest scores.", "G6")
        n = self.db.value("SELECT COUNT(*) FROM categories WHERE section_id = ?", [section_id])
        vals = {"section_id": section_id, "name": name, "weight": weight, "drop_lowest": drop, "color": b.get("color") or CAT_COLORS[n % len(CAT_COLORS)]}
        if category_id:
            self.db.update("categories", category_id, vals)
            self.log(self.teacher_name(teacher_id), "category", f"{name} {weight}%")
            return category_id
        return self.db.insert("categories", vals)

    def delete_category(self, teacher_id: int, category_id: int) -> None:
        c = self.db.row("SELECT * FROM categories WHERE id = ?", [category_id])
        self.need(c is not None, "That category does not exist.")
        assert c is not None
        self.can_edit(teacher_id, c["section_id"])
        self.need(not self.db.value("SELECT COUNT(*) FROM assignments WHERE category_id = ?", [category_id]), "Move or delete its assignments first.")
        self.db.run("DELETE FROM categories WHERE id = ?", [category_id])

    # ------------------------------------------------------------ assignments
    def save_assignment(self, teacher_id: int, section_id: int, b: dict[str, Any], assignment_id: int | None = None) -> int:
        self.can_edit(teacher_id, section_id)
        title = str(b.get("title", "")).strip()
        self.need(len(title) >= 2, "Give the assignment a title.")
        pts = float(b.get("points") or 0)
        self.need(0 < pts <= 1000, "Points must be above 0.")
        due = self.parse_day(b.get("due_day", "")).isoformat()
        cat = self.db.row("SELECT * FROM categories WHERE id = ? AND section_id = ?", [int(b.get("category_id") or 0), section_id])
        self.need(cat is not None, "Pick a category of this class.")
        sec = self.section(section_id)
        term = self.db.row("SELECT * FROM terms WHERE id = ?", [sec["term_id"]])
        assert term is not None
        self.need(term["start_day"] <= due <= term["end_day"], f"The due date must be inside {sec['term']} ({term['start_day']} to {term['end_day']}).")
        vals = {"section_id": section_id, "category_id": int(b["category_id"]), "title": title, "description": str(b.get("description", "")), "due_day": due, "points": pts,
                "extra_credit": 1 if b.get("extra_credit") else 0, "published": 0 if b.get("published") in (0, False, "0") else 1, "standard_id": int(b.get("standard_id") or 0) or None}
        if assignment_id:
            self.db.update("assignments", assignment_id, vals)
            self.log(self.teacher_name(teacher_id), "assignment", f"Updated {title}")
            return assignment_id
        new = self.db.insert("assignments", vals)
        self.log(self.teacher_name(teacher_id), "assignment", f"Created {title} ({sec['code']})")
        return new

    def assignment(self, assignment_id: int) -> dict[str, Any]:
        a = self.db.row("SELECT * FROM assignments WHERE id = ?", [assignment_id])
        self.need(a is not None, "That assignment does not exist.")
        assert a is not None
        return a

    def delete_assignment(self, teacher_id: int, assignment_id: int) -> None:
        a = self.assignment(assignment_id)
        self.can_edit(teacher_id, a["section_id"])
        self.db.run("DELETE FROM scores WHERE assignment_id = ?", [assignment_id])
        self.db.run("DELETE FROM assignments WHERE id = ?", [assignment_id])
        self.log(self.teacher_name(teacher_id), "assignment", f"Deleted {a['title']}")

    def publish(self, teacher_id: int, assignment_id: int, on: bool) -> None:
        a = self.assignment(assignment_id)
        self.can_edit(teacher_id, a["section_id"])
        self.db.update("assignments", assignment_id, {"published": 1 if on else 0})

    # ------------------------------------------------------------ scores (G11, G12, G14)
    def set_score(self, teacher_id: int, assignment_id: int, student_id: int, points: Any = None, flag: str = "", days_late: int = 0, comment: str = "") -> dict[str, Any]:
        a = self.assignment(assignment_id)
        self.can_edit(teacher_id, a["section_id"])
        self.need(flag in FLAGS, "Unknown score flag.")
        self.need(bool(self.db.value("SELECT 1 FROM enrollments WHERE student_id = ? AND section_id = ? AND status = 'enrolled'", [student_id, a["section_id"]], 0)), "That student is not in this class.")
        pts: float | None = None
        if points not in (None, ""):
            try:
                pts = round(float(points), 2)
            except (TypeError, ValueError):
                self.need(False, "A score must be a number.")
            assert pts is not None
            self.need(pts >= 0, "A score cannot be negative.")
            self.need(pts <= a["points"] or bool(a["extra_credit"]), f"A score above {a['points']:g} needs an extra credit assignment.", "G12")
            self.need(pts <= a["points"] * 2, "That score is more than twice the points possible.", "G12")
        if flag == "late":
            self.need(days_late > 0, "Say how many days late.")
        if flag in ("missing", "exempt", "absent"):
            pts = None
        if pts is None and flag == "" and not comment:
            self.db.run("DELETE FROM scores WHERE assignment_id = ? AND student_id = ?", [assignment_id, student_id])
            return {"ok": True, "cleared": True, "grade": self.compute(student_id, a["section_id"])}
        old = self.db.row("SELECT id FROM scores WHERE assignment_id = ? AND student_id = ?", [assignment_id, student_id])
        vals = {"points": pts, "flag": flag, "days_late": days_late if flag == "late" else 0, "comment": comment, "graded_at": self.stamp()}
        if old:
            self.db.update("scores", old["id"], vals)
        else:
            self.db.insert("scores", {"assignment_id": assignment_id, "student_id": student_id, **vals})
        return {"ok": True, "grade": self.compute(student_id, a["section_id"])}

    def bulk(self, teacher_id: int, assignment_id: int, action: str, value: Any = None) -> int:
        """Whole-column helpers: fill ungraded with missing, with a score, or mark exempt."""
        a = self.assignment(assignment_id)
        self.can_edit(teacher_id, a["section_id"])
        studs = [r["student_id"] for r in self.db.rows("SELECT student_id FROM enrollments WHERE section_id = ? AND status = 'enrolled'", [a["section_id"]])]
        have = {r["student_id"] for r in self.db.rows("SELECT student_id FROM scores WHERE assignment_id = ?", [assignment_id])}
        n = 0
        for sid in studs:
            if sid in have:
                continue
            if action == "missing":
                self.set_score(teacher_id, assignment_id, sid, None, "missing")
            elif action == "full":
                self.set_score(teacher_id, assignment_id, sid, a["points"])
            elif action == "score":
                self.set_score(teacher_id, assignment_id, sid, value)
            elif action == "exempt":
                self.set_score(teacher_id, assignment_id, sid, None, "exempt")
            else:
                self.need(False, "Unknown action.")
            n += 1
        self.log(self.teacher_name(teacher_id), "bulk", f"{action} on {a['title']} ({n} students)")
        return n

    def override(self, teacher_id: int, student_id: int, section_id: int, pct: Any, note: str) -> dict[str, Any]:
        self.can_edit(teacher_id, section_id)
        if pct in (None, ""):
            self.db.run("UPDATE enrollments SET override_pct = NULL, override_note = '' WHERE student_id = ? AND section_id = ?", [student_id, section_id])
        else:
            v = float(pct)
            self.need(0 <= v <= 120, "The grade must be between 0 and 120.")
            self.need(len(note.strip()) >= 5, "Explain why the grade is overridden.")
            self.db.run("UPDATE enrollments SET override_pct = ?, override_note = ? WHERE student_id = ? AND section_id = ?", [v, note.strip(), student_id, section_id])
            self.log(self.teacher_name(teacher_id), "override", f"{self.student(student_id)['name']} {v:g}% {note.strip()}")
        return self.compute(student_id, section_id)

    # ------------------------------------------------------------ grade setup: the one place the formula lives
    FORMULAS = ("weighted", "points")

    def grade_setup(self, section_id: int) -> dict[str, Any]:
        """Everything that decides the class grade, in one payload."""
        sec = self.section(section_id)
        cats = self.db.rows("SELECT * FROM categories WHERE section_id = ? ORDER BY id", [section_id])
        return {"section": sec, "formula": self.grade_formula(section_id), "missing_floor": sec["missing_floor"], "late_penalty": sec["late_penalty"],
                "late_cap": sec["late_cap"], "categories": cats, "weights_total": sum(c["weight"] for c in cats)}

    def save_grade_setup(self, teacher_id: int, section_id: int, b: dict[str, Any]) -> dict[str, Any]:
        sec = self.can_edit(teacher_id, section_id)
        formula = str(b.get("formula") or "weighted")
        self.need(formula in self.FORMULAS, "Pick one of the two formulas.", "G16")
        floor = float(b.get("missing_floor") if b.get("missing_floor") not in (None, "") else 0)
        self.need(-1 <= floor <= 100, "Missing work counts as 0 to 100 percent, or is left out of the total.", "G16")
        pen = float(b.get("late_penalty") or 0)
        cap = float(b.get("late_cap") or 0)
        self.need(0 <= pen <= 100 and 0 <= cap <= 100, "The late penalty and its cap are percentages.", "G16")
        self.need(cap >= pen or cap == 0, "The late cap must be at least the daily penalty.", "G16")
        self.db.update("sections", section_id, {"missing_floor": floor, "late_penalty": pen, "late_cap": cap})
        self.db.run("INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value", [f"formula:{section_id}", formula])
        self.log(self.teacher_name(teacher_id), "grade setup", f"{sec['code']}: {formula}, missing {floor:g}%, late {pen:g}%/day, cap {cap:g}%")
        return self.grade_setup(section_id)

    def report(self, student_id: int, section_id: int) -> dict[str, Any]:
        """One student in one class: every assignment, every category average, the final grade."""
        g = self.compute(student_id, section_id, with_items=True)
        g["section"] = self.section(section_id)
        g["student"] = self.student(student_id)
        g["setup"] = self.grade_setup(section_id)
        return g

    # ------------------------------------------------------------ student side
    def student_courses(self, student_id: int, term_id: int = 0, visible_only: bool = False) -> list[dict[str, Any]]:
        term = term_id or int(self.current_term()["id"])
        out = []
        for e in self.db.rows("SELECT e.section_id FROM enrollments e JOIN sections s ON s.id = e.section_id WHERE e.student_id = ? AND e.status = 'enrolled' AND s.term_id = ? ORDER BY s.period_id", [student_id, term]):
            g = self.compute(student_id, e["section_id"])
            sec = self.section(e["section_id"])
            g.update({"room": sec["room"], "start_time": sec["start_time"], "end_time": sec["end_time"], "term_closed": sec["term_closed"]})
            out.append(g)
        return out

    def course_detail(self, student_id: int, section_id: int, visible_only: bool = False) -> dict[str, Any]:
        self.need(bool(self.db.value("SELECT 1 FROM enrollments WHERE student_id = ? AND section_id = ?", [student_id, section_id], 0)), "That student is not in this class.")
        g = self.compute(student_id, section_id, with_items=True)
        g["items"] = [i for i in g["items"] if i["published"]]
        g["section"] = self.section(section_id)
        g["announcements"] = self.db.rows("SELECT * FROM announcements WHERE section_id = ? ORDER BY at DESC LIMIT 5", [section_id])
        g["standards"] = self.standards_for(student_id, g["section"]["course_id"])
        return g

    def upcoming(self, student_id: int, days: int = 10) -> list[dict[str, Any]]:
        t = self.today()
        end = (self.parse_day(t).toordinal() + days)
        from datetime import date
        stop = date.fromordinal(end).isoformat()
        return self.db.rows("SELECT a.id, a.title, a.due_day, a.points, c.name AS course, c.color, s.id AS section_id, cat.name AS category FROM assignments a JOIN sections s ON s.id = a.section_id JOIN courses c ON c.id = s.course_id JOIN categories cat ON cat.id = a.category_id JOIN enrollments e ON e.section_id = s.id AND e.student_id = ? AND e.status = 'enrolled' LEFT JOIN scores sc ON sc.assignment_id = a.id AND sc.student_id = e.student_id WHERE a.published = 1 AND a.due_day >= ? AND a.due_day <= ? AND sc.id IS NULL ORDER BY a.due_day, a.id", [student_id, t, stop])

    def recent_scores(self, student_id: int, limit: int = 8) -> list[dict[str, Any]]:
        return self.db.rows("SELECT sc.points, sc.flag, sc.days_late, sc.comment, sc.graded_at, a.title, a.points AS possible, a.id AS assignment_id, a.section_id, c.name AS course, c.color FROM scores sc JOIN assignments a ON a.id = sc.assignment_id JOIN sections s ON s.id = a.section_id JOIN courses c ON c.id = s.course_id WHERE sc.student_id = ? AND a.published = 1 ORDER BY sc.graded_at DESC, sc.id DESC LIMIT ?", [student_id, limit])

    # ------------------------------------------------------------ standards based mastery
    def standards_for(self, student_id: int, course_id: int) -> list[dict[str, Any]]:
        out = []
        for s in self.db.rows("SELECT * FROM standards WHERE course_id = ? ORDER BY code", [course_id]):
            m = self.db.rows("SELECT level, day FROM mastery WHERE student_id = ? AND standard_id = ? ORDER BY day", [student_id, s["id"]])
            s["history"] = m
            s["level"] = m[-1]["level"] if m else None
            out.append(s)
        return out

    def record_mastery(self, teacher_id: int, student_id: int, standard_id: int, level: int) -> None:
        std = self.db.row("SELECT * FROM standards WHERE id = ?", [standard_id])
        self.need(std is not None, "That standard does not exist.")
        assert std is not None
        self.need(1 <= level <= 4, "Mastery is 1 to 4.")
        sec = self.db.row("SELECT s.id FROM sections s JOIN enrollments e ON e.section_id = s.id WHERE s.course_id = ? AND e.student_id = ? AND (s.teacher_id = ? OR ? = 1) LIMIT 1", [std["course_id"], student_id, teacher_id, 1 if self.is_admin(teacher_id) else 0])
        self.need(sec is not None, "You do not teach this student in this course.", "G11")
        day = self.today()
        self.db.run("DELETE FROM mastery WHERE student_id = ? AND standard_id = ? AND day = ?", [student_id, standard_id, day])
        self.db.insert("mastery", {"student_id": student_id, "standard_id": standard_id, "level": level, "day": day})

    def mastery_grid(self, section_id: int) -> dict[str, Any]:
        sec = self.section(section_id)
        stds = self.db.rows("SELECT * FROM standards WHERE course_id = ? ORDER BY code", [sec["course_id"]])
        studs = self.db.rows("SELECT st.id, st.name FROM enrollments e JOIN students st ON st.id = e.student_id WHERE e.section_id = ? AND e.status = 'enrolled' ORDER BY st.name", [section_id])
        rows = []
        for st in studs:
            lv = {}
            for s in stds:
                last = self.db.row("SELECT level FROM mastery WHERE student_id = ? AND standard_id = ? ORDER BY day DESC, id DESC", [st["id"], s["id"]])
                lv[str(s["id"])] = last["level"] if last else None
            rows.append({"student": st, "levels": lv})
        return {"section": sec, "standards": stds, "rows": rows}
