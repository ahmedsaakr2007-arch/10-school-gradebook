"""Student information logic: students, enrolment, attendance, conduct, report cards, messages and conferences."""

from __future__ import annotations

import json
from datetime import date, timedelta
from typing import Any

from logic.gradebook import Gradebook

SLOTS = ["15:00", "15:15", "15:30", "15:45", "16:00", "16:15", "16:30", "16:45"]


class SIS(Gradebook):
    # ------------------------------------------------------------ students
    def students(self, q: str = "", grade_level: int = 0, status: str = "", risk: bool = False) -> list[dict[str, Any]]:
        sql = "SELECT * FROM students WHERE 1 = 1"
        args: list[Any] = []
        if q:
            sql += " AND (name LIKE ? OR code LIKE ? OR homeroom LIKE ?)"; args += [f"%{q}%"] * 3
        if grade_level:
            sql += " AND grade_level = ?"; args.append(grade_level)
        if status:
            sql += " AND status = ?"; args.append(status)
        rows = self.db.rows(sql + " ORDER BY grade_level, name", args)
        out = []
        for r in rows:
            r["standing"] = self.standing(r["id"])
            if risk and not r["standing"]["at_risk"]:
                continue
            out.append(r)
        return out

    def standing(self, student_id: int) -> dict[str, Any]:
        lines = self.student_courses(student_id)
        gpa, wgpa = self.gpa_of(lines)
        att = self.attendance_rate(student_id)
        low = [x["course"] for x in lines if x["pct"] is not None and x["pct"] < 70]
        missing = sum(x["missing"] for x in lines)
        worst = max([x["missing"] for x in lines] + [0])
        reasons = []
        if low:
            reasons.append("Grade below 70% in " + ", ".join(low))
        if worst >= 3:
            reasons.append(f"{worst} missing assignments in one class")
        if att["rate"] is not None and att["rate"] < 90:
            reasons.append(f"Attendance {att['rate']:g}%")
        honor = ""
        if lines and gpa >= 3.5 and all((x["pct"] or 0) >= 70 for x in lines):
            honor = "high" if gpa >= 3.8 else "honor"
        return {"gpa": gpa, "weighted_gpa": wgpa, "courses": len(lines), "missing": missing, "attendance": att["rate"], "at_risk": bool(reasons), "reasons": reasons, "honor": honor}

    def student_profile(self, student_id: int) -> dict[str, Any]:
        s = self.student(student_id)
        s["age"] = self.age(s["birth"])
        s["advisor"] = self.teacher_name(s["advisor_id"]) if s["advisor_id"] else ""
        s["guardians"] = self.db.rows("SELECT g.*, sg.primary_contact FROM guardians g JOIN student_guardians sg ON sg.guardian_id = g.id WHERE sg.student_id = ? ORDER BY sg.primary_contact DESC", [student_id])
        return {"student": s, "standing": self.standing(student_id), "courses": self.student_courses(student_id), "attendance": self.attendance_rate(student_id), "incidents": self.incidents(student_id),
                "history": self.history(student_id), "upcoming": self.upcoming(student_id), "recent": self.recent_scores(student_id), "cards": self.cards(student_id, False)}

    def save_student(self, b: dict[str, Any], student_id: int | None = None) -> int:
        name = str(b.get("name", "")).strip()
        self.need(len(name) >= 3, "Enter the student's full name.")
        self.parse_day(b.get("birth", ""))
        age = self.age(b["birth"])
        gl = int(b.get("grade_level") or 0)
        self.need(5 <= age <= 20, "A student must be between 5 and 20 years old.")
        self.need(6 <= gl <= 12, "Grade level must be 6 to 12.")
        vals = {"name": name, "birth": b["birth"][:10], "sex": b.get("sex", "F"), "grade_level": gl, "homeroom": str(b.get("homeroom", f"{gl}A")), "email": self.check_email(b.get("email", "")),
                "phone": str(b.get("phone", "")), "address": str(b.get("address", "")), "status": b.get("status", "active"), "notes": str(b.get("notes", "")), "advisor_id": int(b.get("advisor_id") or 0) or None}
        if student_id:
            self.db.update("students", student_id, vals)
            return student_id
        code = f"S{26}{self.db.value('SELECT COALESCE(MAX(id), 0) + 1 FROM students'):04d}"
        new = self.db.insert("students", {"code": code, **vals})
        gname = str(b.get("guardian_name", "")).strip()
        if gname:
            gid = self.db.insert("guardians", {"name": gname, "email": self.check_email(b.get("guardian_email", "")), "phone": str(b.get("guardian_phone", "")), "relation": "parent"})
            self.db.insert("student_guardians", {"student_id": new, "guardian_id": gid, "primary_contact": 1})
        self.log("Registrar", "student", f"Enrolled {name} in grade {gl}")
        return new

    def history(self, student_id: int) -> list[dict[str, Any]]:
        """Past terms: GPA from report cards (G10)."""
        out = []
        for c in self.db.rows("SELECT rc.*, t.name AS term FROM report_cards rc JOIN terms t ON t.id = rc.term_id WHERE rc.student_id = ? ORDER BY t.start_day", [student_id]):
            out.append({"term": c["term"], "gpa": c["gpa"], "weighted_gpa": c["weighted_gpa"], "honor": c["honor"]})
        return out

    # ------------------------------------------------------------ enrolment (G17, G18)
    def enroll(self, student_id: int, section_id: int) -> int:
        sec = self.section(section_id)
        st = self.student(student_id)
        self.need(st["status"] == "active", "Only active students can enrol.")
        self.need(not sec["term_closed"], "This term is closed.", "G14")
        taken = self.db.value("SELECT COUNT(*) FROM enrollments WHERE section_id = ? AND status = 'enrolled'", [section_id])
        self.need(taken < sec["capacity"], "This class is full.", "G17")
        clash = self.db.row("SELECT c.name FROM enrollments e JOIN sections s ON s.id = e.section_id JOIN courses c ON c.id = s.course_id WHERE e.student_id = ? AND e.status = 'enrolled' AND s.term_id = ? AND s.period_id = ?", [student_id, sec["term_id"], sec["period_id"]])
        self.need(clash is None, f"{st['name']} already has {clash['name'] if clash else ''} in {sec['period']}.", "G18")
        old = self.db.row("SELECT id FROM enrollments WHERE student_id = ? AND section_id = ?", [student_id, section_id])
        if old:
            self.db.update("enrollments", old["id"], {"status": "enrolled"})
            return int(old["id"])
        new = self.db.insert("enrollments", {"student_id": student_id, "section_id": section_id})
        self.log("Registrar", "enrol", f"{st['name']} into {sec['code']} {sec['name']}")
        return new

    def drop(self, student_id: int, section_id: int) -> None:
        sec = self.section(section_id)
        self.need(not sec["term_closed"], "This term is closed.", "G14")
        self.db.run("UPDATE enrollments SET status = 'dropped' WHERE student_id = ? AND section_id = ?", [student_id, section_id])
        self.log("Registrar", "drop", f"{self.student(student_id)['name']} left {sec['code']}")

    # ------------------------------------------------------------ attendance (G13)
    def roster_day(self, day: str, grade_level: int = 0) -> list[dict[str, Any]]:
        self.parse_day(day)
        sql = "SELECT s.id, s.name, s.code, s.grade_level, s.homeroom, a.status, a.note FROM students s LEFT JOIN attendance a ON a.student_id = s.id AND a.day = ? AND a.period_id IS NULL WHERE s.status = 'active'"
        args: list[Any] = [day]
        if grade_level:
            sql += " AND s.grade_level = ?"; args.append(grade_level)
        return self.db.rows(sql + " ORDER BY s.grade_level, s.name", args)

    def mark(self, student_id: int, day: str, status: str, note: str = "", actor: str = "Office") -> None:
        self.need(status in ("P", "A", "T", "E"), "Use P, A, T or E.", "G13")
        self.need(self.parse_day(day) <= self.parse_day(self.today()), "You cannot take attendance for a future day.")
        self.student(student_id)
        self.db.run("DELETE FROM attendance WHERE student_id = ? AND day = ? AND period_id IS NULL", [student_id, day])
        self.db.insert("attendance", {"student_id": student_id, "day": day, "period_id": None, "status": status, "note": note})
        if status == "A":
            self.log(actor, "absent", self.student(student_id)["name"])

    def mark_all(self, day: str, grade_level: int, status: str = "P", actor: str = "Office") -> int:
        n = 0
        for r in self.roster_day(day, grade_level):
            if r["status"] is None:
                self.mark(r["id"], day, status, "", actor); n += 1
        return n

    def attendance_rate(self, student_id: int) -> dict[str, Any]:
        rows = self.db.rows("SELECT status, COUNT(*) AS n FROM attendance WHERE student_id = ? AND period_id IS NULL GROUP BY status", [student_id])
        c = {r["status"]: r["n"] for r in rows}
        total = sum(c.values())
        absent = c.get("A", 0) + c.get("T", 0) // 3                      # G13
        rate = round(100.0 * (total - absent) / total, 1) if total else None
        return {"rate": rate, "present": c.get("P", 0), "absent": c.get("A", 0), "tardy": c.get("T", 0), "excused": c.get("E", 0), "days": total}

    def attendance_log(self, student_id: int, limit: int = 40) -> list[dict[str, Any]]:
        return self.db.rows("SELECT day, status, note FROM attendance WHERE student_id = ? AND period_id IS NULL ORDER BY day DESC LIMIT ?", [student_id, limit])

    def attendance_summary(self, day: str) -> dict[str, Any]:
        rows = self.db.rows("SELECT status, COUNT(*) AS n FROM attendance WHERE day = ? AND period_id IS NULL GROUP BY status", [day])
        c = {r["status"]: r["n"] for r in rows}
        total = self.db.value("SELECT COUNT(*) FROM students WHERE status = 'active'")
        return {"day": day, "present": c.get("P", 0), "absent": c.get("A", 0), "tardy": c.get("T", 0), "excused": c.get("E", 0), "unmarked": total - sum(c.values()), "total": total}

    # ------------------------------------------------------------ conduct
    def incidents(self, student_id: int = 0, kind: str = "") -> list[dict[str, Any]]:
        sql = "SELECT i.*, t.name AS teacher, s.name AS student FROM incidents i LEFT JOIN teachers t ON t.id = i.teacher_id JOIN students s ON s.id = i.student_id WHERE 1 = 1"
        args: list[Any] = []
        if student_id:
            sql += " AND i.student_id = ?"; args.append(student_id)
        if kind:
            sql += " AND i.kind = ?"; args.append(kind)
        return self.db.rows(sql + " ORDER BY i.day DESC, i.id DESC LIMIT 100", args)

    def add_incident(self, teacher_id: int, student_id: int, kind: str, title: str, detail: str = "") -> int:
        self.need(kind in ("praise", "minor", "major"), "Pick praise, minor or major.")
        self.need(len(title.strip()) >= 3, "Write a short title.")
        self.student(student_id)
        pts = {"praise": 2, "minor": -1, "major": -3}[kind]
        return self.db.insert("incidents", {"student_id": student_id, "teacher_id": teacher_id, "day": self.today(), "kind": kind, "title": title.strip(), "detail": detail, "points": pts})

    # ------------------------------------------------------------ report cards (G10, G16, G20)
    def build_cards(self, term_id: int, actor: str = "Registrar") -> int:
        term = self.db.row("SELECT * FROM terms WHERE id = ?", [term_id])
        self.need(term is not None, "That term does not exist.")
        assert term is not None
        n = 0
        for st in self.db.rows("SELECT id FROM students WHERE status = 'active'"):
            lines = self.student_courses(st["id"], term_id)
            if not lines:
                continue
            gpa, wgpa = self.gpa_of(lines)
            honor = ""
            if gpa >= 3.5 and all((x["pct"] or 0) >= 70 for x in lines if x["pct"] is not None):
                honor = "high" if gpa >= 3.8 else "honor"
            slim = [{"course": x["course"], "teacher": x["teacher"], "pct": x["pct"], "letter": x["letter"], "credits": x["credits"], "level": x["level"]} for x in lines]
            old = self.db.row("SELECT id, released FROM report_cards WHERE student_id = ? AND term_id = ?", [st["id"], term_id])
            vals = {"gpa": gpa, "weighted_gpa": wgpa, "honor": honor, "created_at": self.stamp(), "lines": json.dumps(slim)}
            if old:
                self.db.update("report_cards", old["id"], vals)
            else:
                self.db.insert("report_cards", {"student_id": st["id"], "term_id": term_id, "released": 0, "comment": "", **vals})
            n += 1
        self.log(actor, "report cards", f"Built {n} cards for {term['name']}")
        return n

    def close_term(self, term_id: int, actor: str = "Registrar") -> dict[str, Any]:
        self.need(self.db.row("SELECT 1 FROM terms WHERE id = ?", [term_id]) is not None, "That term does not exist.")
        n = self.build_cards(term_id, actor)
        self.db.update("terms", term_id, {"closed": 1})
        self.log(actor, "term closed", f"Term {term_id}, {n} report cards")
        return {"cards": n}

    def release_cards(self, term_id: int, actor: str = "Registrar") -> int:
        t = self.db.row("SELECT * FROM terms WHERE id = ?", [term_id])
        self.need(t is not None and t["closed"] == 1, "Close the term before releasing its report cards.", "G20")
        n = self.db.value("SELECT COUNT(*) FROM report_cards WHERE term_id = ? AND released = 0", [term_id])
        self.db.run("UPDATE report_cards SET released = 1 WHERE term_id = ?", [term_id])
        self.log(actor, "release", f"{n} report cards")
        return int(n)

    def cards(self, student_id: int, released_only: bool = True) -> list[dict[str, Any]]:
        sql = "SELECT rc.*, t.name AS term, t.closed FROM report_cards rc JOIN terms t ON t.id = rc.term_id WHERE rc.student_id = ?"
        if released_only:
            sql += " AND rc.released = 1 AND t.closed = 1"
        rows = self.db.rows(sql + " ORDER BY t.start_day DESC", [student_id])
        for r in rows:
            r["lines"] = json.loads(r["lines"])
        return rows

    def honor_roll(self, term_id: int = 0) -> list[dict[str, Any]]:
        t = term_id or int(self.db.value("SELECT MAX(term_id) FROM report_cards", [], 0))
        return self.db.rows("SELECT rc.gpa, rc.weighted_gpa, rc.honor, s.id, s.name, s.grade_level FROM report_cards rc JOIN students s ON s.id = rc.student_id WHERE rc.term_id = ? AND rc.honor != '' ORDER BY rc.gpa DESC, s.name", [t])

    # ------------------------------------------------------------ messages, announcements, conferences
    def thread(self, student_id: int, teacher_id: int) -> list[dict[str, Any]]:
        return self.db.rows("SELECT * FROM messages WHERE student_id = ? AND teacher_id = ? ORDER BY at, id", [student_id, teacher_id])

    def inbox(self, teacher_id: int) -> list[dict[str, Any]]:
        return self.db.rows("SELECT m.student_id, s.name AS student, MAX(m.at) AS at, (SELECT body FROM messages x WHERE x.student_id = m.student_id AND x.teacher_id = m.teacher_id ORDER BY x.at DESC, x.id DESC LIMIT 1) AS last, SUM(CASE WHEN m.sender != 'teacher' AND m.seen = 0 THEN 1 ELSE 0 END) AS unread FROM messages m JOIN students s ON s.id = m.student_id WHERE m.teacher_id = ? GROUP BY m.student_id ORDER BY at DESC", [teacher_id])

    def send_message(self, student_id: int, teacher_id: int, sender: str, body: str) -> int:
        self.need(len(body.strip()) >= 2, "Write a message.")
        self.need(sender in ("teacher", "guardian", "student"), "Unknown sender.")
        if sender == "teacher":
            self.db.run("UPDATE messages SET seen = 1 WHERE student_id = ? AND teacher_id = ? AND sender != 'teacher'", [student_id, teacher_id])
        return self.db.insert("messages", {"student_id": student_id, "teacher_id": teacher_id, "sender": sender, "body": body.strip(), "at": self.stamp(), "seen": 1 if sender == "teacher" else 0})

    def post_announcement(self, teacher_id: int, section_id: int, title: str, body: str) -> int:
        self.need(len(title.strip()) >= 3 and len(body.strip()) >= 3, "Write a title and a message.")
        if section_id:
            self.can_edit(teacher_id, section_id) if not self.section(section_id)["term_closed"] else None
        return self.db.insert("announcements", {"section_id": section_id or None, "author": self.teacher_name(teacher_id), "title": title.strip(), "body": body.strip(), "at": self.stamp(), "audience": "all"})

    def announcements(self, student_id: int = 0) -> list[dict[str, Any]]:
        if student_id:
            return self.db.rows("SELECT a.*, c.name AS course FROM announcements a LEFT JOIN sections s ON s.id = a.section_id LEFT JOIN courses c ON c.id = s.course_id WHERE a.section_id IS NULL OR a.section_id IN (SELECT section_id FROM enrollments WHERE student_id = ? AND status = 'enrolled') ORDER BY a.at DESC LIMIT 20", [student_id])
        return self.db.rows("SELECT a.*, c.name AS course FROM announcements a LEFT JOIN sections s ON s.id = a.section_id LEFT JOIN courses c ON c.id = s.course_id ORDER BY a.at DESC LIMIT 30")

    def conference_days(self) -> list[str]:
        d = self.parse_day(self.today())
        out, k = [], 1
        while len(out) < 4:
            x = d + timedelta(days=k); k += 1
            if x.weekday() in (1, 3):
                out.append(x.isoformat())
        return out

    def conference_slots(self, teacher_id: int, day: str) -> list[dict[str, Any]]:
        taken = {r["slot"] for r in self.db.rows("SELECT slot FROM conferences WHERE teacher_id = ? AND day = ? AND status = 'booked'", [teacher_id, day])}
        return [{"slot": s, "free": s not in taken} for s in SLOTS]

    def book_conference(self, student_id: int, teacher_id: int, day: str, slot: str, note: str = "") -> int:
        self.need(day in self.conference_days(), "Pick one of the conference days.")
        self.need(slot in SLOTS, "Pick a time slot.")
        self.need(not self.db.value("SELECT 1 FROM conferences WHERE teacher_id = ? AND day = ? AND slot = ? AND status = 'booked'", [teacher_id, day, slot], 0), "That time is already taken.")
        self.need(not self.db.value("SELECT 1 FROM conferences WHERE student_id = ? AND day = ? AND slot = ? AND status = 'booked'", [student_id, day, slot], 0), "You already have a meeting at that time.")
        self.db.run("DELETE FROM conferences WHERE teacher_id = ? AND day = ? AND slot = ? AND status = 'cancelled'", [teacher_id, day, slot])
        return self.db.insert("conferences", {"student_id": student_id, "teacher_id": teacher_id, "day": day, "slot": slot, "note": note})

    def conferences(self, student_id: int = 0, teacher_id: int = 0) -> list[dict[str, Any]]:
        sql = "SELECT c.*, s.name AS student, t.name AS teacher FROM conferences c JOIN students s ON s.id = c.student_id JOIN teachers t ON t.id = c.teacher_id WHERE c.day >= ? AND c.status = 'booked'"
        args: list[Any] = [self.today()]
        if student_id:
            sql += " AND c.student_id = ?"; args.append(student_id)
        if teacher_id:
            sql += " AND c.teacher_id = ?"; args.append(teacher_id)
        return self.db.rows(sql + " ORDER BY c.day, c.slot", args)

    def cancel_conference(self, conference_id: int) -> None:
        self.db.update("conferences", conference_id, {"status": "cancelled"})
