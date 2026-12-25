"""ClassBookHub: the one object the UI tier talks to. Dashboards, schedules, reports and settings on top of the gradebook and SIS."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from logic.sis import SIS


class ClassBookHub(SIS):
    # ------------------------------------------------------------ sessions and lookups
    def who(self) -> dict[str, Any]:
        return {"teachers": self.db.rows("SELECT id, name, department, role FROM teachers WHERE active = 1 ORDER BY role DESC, id"),
                "students": self.db.rows("SELECT id, name, code, grade_level FROM students WHERE status = 'active' ORDER BY id LIMIT 24"),
                "guardians": self.db.rows("SELECT g.id, g.name, sg.student_id, s.name AS student FROM guardians g JOIN student_guardians sg ON sg.guardian_id = g.id AND sg.primary_contact = 1 JOIN students s ON s.id = sg.student_id ORDER BY g.id LIMIT 24")}

    def lookups(self) -> dict[str, Any]:
        return {"terms": self.db.rows("SELECT * FROM terms ORDER BY start_day"), "current_term": self.current_term(), "periods": self.db.rows("SELECT * FROM periods ORDER BY id"), "teachers": self.db.rows("SELECT id, name, department FROM teachers WHERE active = 1 ORDER BY name"),
                "courses": self.db.rows("SELECT * FROM courses ORDER BY subject, name"), "scale": self.scale(), "rooms": self.db.rows("SELECT * FROM rooms ORDER BY name"), "school": self.setting("school_name", "Nile Valley High School")}

    def search(self, q: str) -> dict[str, Any]:
        q = q.strip()
        if len(q) < 2:
            return {"students": [], "sections": [], "assignments": []}
        return {"students": self.students(q=q)[:8], "sections": self.db.rows("SELECT s.id, s.name, c.name AS course, c.code FROM sections s JOIN courses c ON c.id = s.course_id WHERE c.name LIKE ? OR c.code LIKE ? OR s.name LIKE ? LIMIT 6", [f"%{q}%"] * 3),
                "assignments": self.db.rows("SELECT a.id, a.title, a.section_id, c.name AS course FROM assignments a JOIN sections s ON s.id = a.section_id JOIN courses c ON c.id = s.course_id WHERE a.title LIKE ? ORDER BY a.due_day DESC LIMIT 6", [f"%{q}%"])}

    # ------------------------------------------------------------ teacher home
    def teacher_home(self, teacher_id: int) -> dict[str, Any]:
        t = self.db.row("SELECT * FROM teachers WHERE id = ?", [teacher_id])
        self.need(t is not None, "That teacher does not exist.")
        term = self.current_term()
        secs = self.sections(teacher_id, term["id"])
        queue = self.db.rows("SELECT a.id, a.title, a.due_day, a.points, a.section_id, c.name AS course, c.color, (SELECT COUNT(*) FROM enrollments e WHERE e.section_id = a.section_id AND e.status = 'enrolled') AS total, (SELECT COUNT(*) FROM scores s WHERE s.assignment_id = a.id) AS graded FROM assignments a JOIN sections s ON s.id = a.section_id JOIN courses c ON c.id = s.course_id WHERE s.teacher_id = ? AND s.term_id = ? AND a.published = 1 AND a.due_day <= ? ORDER BY a.due_day DESC", [teacher_id, term["id"], self.today()])
        queue = [x for x in queue if x["graded"] < x["total"]]
        queue_total = len(queue)
        togo_total = sum(x["total"] - x["graded"] for x in queue)
        queue = queue[:8]
        risk = []
        for s in secs:
            for r in self.db.rows("SELECT e.student_id, st.name FROM enrollments e JOIN students st ON st.id = e.student_id WHERE e.section_id = ? AND e.status = 'enrolled'", [s["id"]]):
                g = self.compute(r["student_id"], s["id"])
                if g["pct"] is not None and (g["pct"] < 70 or g["missing"] >= 3):
                    risk.append({"student_id": r["student_id"], "student": r["name"], "course": s["course"], "section_id": s["id"], "pct": g["pct"], "letter": g["letter"], "missing": g["missing"]})
        risk.sort(key=lambda x: x["pct"])
        return {"teacher": t, "term": term, "sections": secs, "queue": queue, "queue_total": queue_total, "togo_total": togo_total, "risk": risk[:10], "inbox": self.inbox(teacher_id)[:5], "conferences": self.conferences(teacher_id=teacher_id)[:6],
                "unread": sum(int(x["unread"]) for x in self.inbox(teacher_id)), "schedule": self.week(teacher_id=teacher_id)}

    def week(self, student_id: int = 0, teacher_id: int = 0) -> list[dict[str, Any]]:
        term = self.current_term()
        if student_id:
            rows = self.db.rows("SELECT s.id, c.name AS course, c.color, p.id AS pid, p.name AS period, p.start_time, p.end_time, r.name AS room, t.name AS teacher FROM enrollments e JOIN sections s ON s.id = e.section_id JOIN courses c ON c.id = s.course_id JOIN periods p ON p.id = s.period_id LEFT JOIN rooms r ON r.id = s.room_id JOIN teachers t ON t.id = s.teacher_id WHERE e.student_id = ? AND e.status = 'enrolled' AND s.term_id = ? ORDER BY p.id", [student_id, term["id"]])
        else:
            rows = self.db.rows("SELECT s.id, c.name AS course, c.color, p.id AS pid, p.name AS period, p.start_time, p.end_time, r.name AS room, s.name AS teacher FROM sections s JOIN courses c ON c.id = s.course_id JOIN periods p ON p.id = s.period_id LEFT JOIN rooms r ON r.id = s.room_id WHERE s.teacher_id = ? AND s.term_id = ? ORDER BY p.id", [teacher_id, term["id"]])
        return rows

    # ------------------------------------------------------------ student and parent home
    def student_home(self, student_id: int) -> dict[str, Any]:
        p = self.student_profile(student_id)
        s = p["student"]
        return {**p, "week": self.week(student_id=student_id), "announcements": self.announcements(student_id)[:5], "honor_rank": self.rank(student_id), "attendance_log": self.attendance_log(student_id, 14), "term": self.current_term(),
                "guardian_view": None, "advisor_id": s["advisor_id"]}

    def rank(self, student_id: int) -> dict[str, Any]:
        s = self.student(student_id)
        mates = [x["id"] for x in self.db.rows("SELECT id FROM students WHERE grade_level = ? AND status = 'active'", [s["grade_level"]])]
        gpas = sorted(((self.standing(i)["weighted_gpa"], i) for i in mates), reverse=True)
        pos = next((k + 1 for k, (_, i) in enumerate(gpas) if i == student_id), 0)
        return {"position": pos, "of": len(gpas), "grade_level": s["grade_level"]}

    def teachers_of(self, student_id: int) -> list[dict[str, Any]]:
        return self.db.rows("SELECT DISTINCT t.id, t.name, t.department FROM enrollments e JOIN sections s ON s.id = e.section_id JOIN teachers t ON t.id = s.teacher_id WHERE e.student_id = ? AND e.status = 'enrolled' AND s.term_id = ? ORDER BY t.name", [student_id, self.current_term()["id"]])

    # ------------------------------------------------------------ admin dashboard
    def dashboard(self) -> dict[str, Any]:
        term = self.current_term()
        studs = [s for s in self.students() if s["status"] == "active"]
        at_risk = [s for s in studs if s["standing"]["at_risk"]]
        honor = [s for s in studs if s["standing"]["honor"]]
        by_grade: dict[int, int] = {}
        for s in studs:
            by_grade[s["grade_level"]] = by_grade.get(s["grade_level"], 0) + 1
        att = self.attendance_summary(self.school_day())
        trend = []
        for k in range(13, -1, -1):
            d = (self.parse_day(self.today()) - timedelta(days=k))
            if d.weekday() >= 5:
                continue
            a = self.attendance_summary(d.isoformat())
            tot = a["present"] + a["absent"] + a["tardy"] + a["excused"]
            trend.append({"day": d.isoformat(), "rate": round(100.0 * (a["present"] + a["tardy"] + a["excused"]) / tot, 1) if tot else None})
        return {"term": term, "students": len([s for s in studs if s["status"] == "active"]), "teachers": self.db.value("SELECT COUNT(*) FROM teachers WHERE active = 1"), "sections": self.db.value("SELECT COUNT(*) FROM sections WHERE term_id = ?", [term["id"]]),
                "avg_gpa": round(sum(s["standing"]["weighted_gpa"] for s in studs) / max(len(studs), 1), 2), "at_risk": at_risk[:8], "at_risk_total": len(at_risk), "honor_total": len(honor), "by_grade": [{"grade": g, "n": n} for g, n in sorted(by_grade.items())],
                "attendance": att, "attendance_trend": trend, "distribution": self.distribution(), "announcements": self.announcements()[:4], "incidents": self.incidents()[:5],
                "open_cards": self.db.value("SELECT COUNT(*) FROM report_cards WHERE released = 0"), "term_days_left": max((self.parse_day(term["end_day"]) - self.parse_day(self.today())).days, 0)}

    def distribution(self) -> list[dict[str, Any]]:
        counts = {s["letter"]: 0 for s in self.scale()}
        term = self.current_term()
        for e in self.db.rows("SELECT e.student_id, e.section_id FROM enrollments e JOIN sections s ON s.id = e.section_id WHERE e.status = 'enrolled' AND s.term_id = ?", [term["id"]]):
            g = self.compute(e["student_id"], e["section_id"])
            if g["pct"] is not None:
                counts[g["letter"]] = counts.get(g["letter"], 0) + 1
        return [{"letter": s["letter"], "n": counts.get(s["letter"], 0), "color": s["color"]} for s in self.scale()]

    # ------------------------------------------------------------ reports
    def reports(self) -> dict[str, Any]:
        term = self.current_term()
        secs = self.sections(term_id=term["id"])
        by_course = [{"course": s["course"], "teacher": s["teacher"], "period": s["period"], "students": s["students"], "average": s["average"], "failing": s["failing"], "section_id": s["id"]} for s in secs]
        by_teacher: dict[str, list[float]] = {}
        for s in secs:
            if s["average"] is not None:
                by_teacher.setdefault(s["teacher"], []).append(s["average"])
        by_subject: dict[str, list[float]] = {}
        for s in secs:
            if s["average"] is not None:
                by_subject.setdefault(s["subject"], []).append(s["average"])
        return {"term": term, "courses": by_course, "teachers": [{"name": k, "average": round(sum(v) / len(v), 1)} for k, v in sorted(by_teacher.items())], "subjects": [{"name": k, "average": round(sum(v) / len(v), 1)} for k, v in sorted(by_subject.items())],
                "distribution": self.distribution(), "gpa_by_grade": [{"grade": g, "gpa": round(sum(x["standing"]["weighted_gpa"] for x in st) / len(st), 2)} for g in range(6, 13) if (st := self.students(grade_level=g, status="active"))],
                "absences": self.db.rows("SELECT s.id, s.name, s.grade_level, SUM(CASE WHEN a.status = 'A' THEN 1 ELSE 0 END) AS absent, SUM(CASE WHEN a.status = 'T' THEN 1 ELSE 0 END) AS tardy FROM attendance a JOIN students s ON s.id = a.student_id WHERE a.period_id IS NULL GROUP BY s.id ORDER BY absent DESC, tardy DESC LIMIT 12"),
                "honor_roll": self.honor_roll()}

    def terms(self) -> list[dict[str, Any]]:
        rows = self.db.rows("SELECT * FROM terms ORDER BY start_day")
        for r in rows:
            r["sections"] = self.db.value("SELECT COUNT(*) FROM sections WHERE term_id = ?", [r["id"]])
            r["cards"] = self.db.value("SELECT COUNT(*) FROM report_cards WHERE term_id = ?", [r["id"]])
            r["released"] = self.db.value("SELECT COUNT(*) FROM report_cards WHERE term_id = ? AND released = 1", [r["id"]])
        return rows

    def teachers(self) -> list[dict[str, Any]]:
        rows = self.db.rows("SELECT * FROM teachers ORDER BY name")
        term = self.current_term()
        for r in rows:
            r["sections"] = self.db.value("SELECT COUNT(*) FROM sections WHERE teacher_id = ? AND term_id = ?", [r["id"], term["id"]])
            r["students"] = self.db.value("SELECT COUNT(DISTINCT e.student_id) FROM enrollments e JOIN sections s ON s.id = e.section_id WHERE s.teacher_id = ? AND s.term_id = ? AND e.status = 'enrolled'", [r["id"], term["id"]])
        return rows

    def master_schedule(self) -> dict[str, Any]:
        term = self.current_term()
        secs = self.sections(term_id=term["id"])
        return {"term": term, "periods": self.db.rows("SELECT * FROM periods ORDER BY id"), "sections": secs}

    def open_sections(self, student_id: int) -> list[dict[str, Any]]:
        st = self.student(student_id)
        term = self.current_term()
        out = []
        for s in self.sections(term_id=term["id"]):
            if abs(s["grade_level"] - st["grade_level"]) > 1:
                continue
            s["enrolled"] = bool(self.db.value("SELECT 1 FROM enrollments WHERE student_id = ? AND section_id = ? AND status = 'enrolled'", [student_id, s["id"]], 0))
            s["seats"] = s["capacity"] - s["students"]
            out.append(s)
        return out

    def get_settings(self) -> dict[str, Any]:
        return {"settings": {r["key"]: r["value"] for r in self.db.rows("SELECT * FROM settings")}, "scale": self.scale()}

    def save_settings(self, b: dict[str, Any]) -> None:
        for k in ("school_name", "default_late_penalty", "default_late_cap", "at_risk_pct"):
            if k in b:
                self.need(str(b[k]).strip() != "", "A setting cannot be empty.")
                self.db.run("INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value", [k, str(b[k]).strip()])
        self.log("Registrar", "settings", "Updated school settings")

    def save_scale(self, rows: list[dict[str, Any]]) -> None:
        mins = [float(r["min_pct"]) for r in rows]
        self.need(len(rows) >= 3 and mins == sorted(mins, reverse=True) and len(set(mins)) == len(mins), "Each letter needs a lower minimum than the one above it.", "G8")
        for r in rows:
            self.db.run("UPDATE grade_scale SET min_pct = ? WHERE letter = ?", [float(r["min_pct"]), r["letter"]])
        self.log("Registrar", "scale", "Changed the grade scale")

    def activity(self) -> list[dict[str, Any]]:
        return self.db.rows("SELECT * FROM activity_log ORDER BY at DESC, id DESC LIMIT 80")
