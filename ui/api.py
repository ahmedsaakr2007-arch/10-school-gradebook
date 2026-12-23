"""JSON routes of the ClassBook web app. The teacher is passed as ?teacher=ID, the student as ?student=ID."""

from __future__ import annotations

from typing import Any, Callable

from logic.hub import ClassBookHub


def _int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def build_routes(hub: ClassBookHub) -> dict[str, Callable[[dict, dict], Any]]:
    def tid(q: dict, b: dict) -> int:
        return _int(q.get("teacher", b.get("teacher")), 1) or 1

    def sid(q: dict, b: dict) -> int:
        return _int(q.get("student", b.get("student")), 1) or 1

    def need_teacher(q: dict, b: dict) -> None:
        hub.need(bool(hub.db.value("SELECT 1 FROM teachers WHERE id = ? AND active = 1", [tid(q, b)], 0)), "Only school staff can do this.")

    def need_admin(q: dict, b: dict) -> None:
        hub.need(hub.is_admin(tid(q, b)), "Only the principal or the registrar can do this.")

    def staff(fn: Callable[[dict, dict], Any]) -> Callable[[dict, dict], Any]:
        def inner(q: dict, b: dict) -> Any:
            need_teacher(q, b)
            return fn(q, b)
        return inner

    def admin(fn: Callable[[dict, dict], Any]) -> Callable[[dict, dict], Any]:
        def inner(q: dict, b: dict) -> Any:
            need_teacher(q, b)
            need_admin(q, b)
            return fn(q, b)
        return inner

    def mine(q: dict, b: dict) -> None:
        """A student or parent may only open their own classes."""
        hub.need(bool(hub.db.value("SELECT 1 FROM enrollments WHERE student_id = ? AND section_id = ?", [sid(q, b), _int(q.get("id", b.get("id")))], 0)), "That is not your class.")

    def course(q: dict, b: dict) -> Any:
        mine(q, b)
        return hub.course_detail(sid(q, b), _int(q.get("id")))

    def score(q: dict, b: dict) -> Any:
        return hub.set_score(tid(q, b), _int(b.get("assignment_id")), _int(b.get("student_id")), b.get("points"), b.get("flag", ""), _int(b.get("days_late")), b.get("comment", ""))

    def card_view(q: dict, b: dict) -> Any:
        return hub.cards(sid(q, b), True)

    def send_msg(q: dict, b: dict) -> Any:
        side = b.get("side", "guardian")
        if side == "teacher":
            need_teacher(q, b)
            return hub.send_message(_int(b.get("student_id")), tid(q, b), "teacher", b.get("body", ""))
        return hub.send_message(sid(q, b), _int(b.get("teacher_id")), "student" if side == "student" else "guardian", b.get("body", ""))

    def signin(q: dict, b: dict) -> Any:

        """The demo account the listing hands out. Nothing changes here."""

        hub.need(str(b.get("user", "")).strip().lower() == "demo" and str(b.get("pass", "")) == "demo1234",

                 "Wrong username or password.")

        return {"ok": True}


    routes: dict[str, Callable[[dict, dict], Any]] = {
        "/api/who": lambda q, b: hub.who(),

        "/api/signin": signin,
        "/api/lookups": lambda q, b: hub.lookups(),
        "/api/search": lambda q, b: hub.search(q.get("q", "")),
        # student and parent side
        "/api/home": lambda q, b: hub.student_home(sid(q, b)),
        "/api/classes": lambda q, b: hub.student_courses(sid(q, b), _int(q.get("term_id"))),
        "/api/class": course,
        "/api/assignments": lambda q, b: {"upcoming": hub.upcoming(sid(q, b), 30), "recent": hub.recent_scores(sid(q, b), 40)},
        "/api/attendance/mine": lambda q, b: {"rate": hub.attendance_rate(sid(q, b)), "log": hub.attendance_log(sid(q, b), 60)},
        "/api/cards": card_view,
        "/api/transcript": lambda q, b: {"student": hub.student(sid(q, b)), "cards": hub.cards(sid(q, b), True), "standing": hub.standing(sid(q, b))},
        "/api/schedule": lambda q, b: hub.week(student_id=sid(q, b)),
        "/api/teachers/mine": lambda q, b: hub.teachers_of(sid(q, b)),
        "/api/thread": lambda q, b: hub.thread(sid(q, b), _int(q.get("teacher_id"))),
        "/api/message/send": send_msg,
        "/api/announcements": lambda q, b: hub.announcements(sid(q, b)),
        "/api/announcements/all": staff(lambda q, b: hub.announcements()),
        "/api/conference/days": lambda q, b: hub.conference_days(),
        "/api/conference/slots": lambda q, b: hub.conference_slots(_int(q.get("teacher_id")), q.get("day", "")),
        "/api/conference/book": lambda q, b: hub.book_conference(sid(q, b), _int(b.get("teacher_id")), b.get("day", ""), b.get("slot", ""), b.get("note", "")),
        "/api/conference/mine": lambda q, b: hub.conferences(student_id=sid(q, b)),
        "/api/conference/cancel": lambda q, b: hub.cancel_conference(_int(b.get("id"))),
        "/api/rank": lambda q, b: hub.rank(sid(q, b)),
        # teacher side
        "/api/teacher/home": staff(lambda q, b: hub.teacher_home(tid(q, b))),
        "/api/sections": staff(lambda q, b: hub.sections(_int(q.get("teacher_id")) or (0 if q.get("all") else tid(q, b)), _int(q.get("term_id")))),
        "/api/gradebook": staff(lambda q, b: hub.gradebook(_int(q.get("id")))),
        "/api/score": staff(score),
        "/api/bulk": staff(lambda q, b: hub.bulk(tid(q, b), _int(b.get("assignment_id")), b.get("action", ""), b.get("value"))),
        "/api/override": staff(lambda q, b: hub.override(tid(q, b), _int(b.get("student_id")), _int(b.get("section_id")), b.get("pct"), b.get("note", ""))),
        "/api/grade/setup": staff(lambda q, b: hub.grade_setup(_int(q.get("id")))),
        "/api/grade/setup/save": staff(lambda q, b: hub.save_grade_setup(tid(q, b), _int(b.get("section_id")), b)),
        "/api/report": staff(lambda q, b: hub.report(_int(q.get("student_id")), _int(q.get("id")))),
        "/api/assignment/save": staff(lambda q, b: hub.save_assignment(tid(q, b), _int(b.get("section_id")), b, _int(b.get("id")) or None)),
        "/api/assignment/delete": staff(lambda q, b: hub.delete_assignment(tid(q, b), _int(b.get("id")))),
        "/api/assignment/publish": staff(lambda q, b: hub.publish(tid(q, b), _int(b.get("id")), bool(b.get("on")))),
        "/api/category/save": staff(lambda q, b: hub.save_category(tid(q, b), _int(b.get("section_id")), b, _int(b.get("id")) or None)),
        "/api/category/delete": staff(lambda q, b: hub.delete_category(tid(q, b), _int(b.get("id")))),
        "/api/student": staff(lambda q, b: hub.student_profile(_int(q.get("id")))),
        "/api/student/class": staff(lambda q, b: hub.course_detail(_int(q.get("student_id")), _int(q.get("id")))),
        "/api/mastery": staff(lambda q, b: hub.mastery_grid(_int(q.get("id")))),
        "/api/mastery/set": staff(lambda q, b: hub.record_mastery(tid(q, b), _int(b.get("student_id")), _int(b.get("standard_id")), _int(b.get("level")))),
        "/api/incident/add": staff(lambda q, b: hub.add_incident(tid(q, b), _int(b.get("student_id")), b.get("kind", ""), b.get("title", ""), b.get("detail", ""))),
        "/api/incidents": staff(lambda q, b: hub.incidents(_int(q.get("student_id")), q.get("kind", ""))),
        "/api/inbox": staff(lambda q, b: hub.inbox(tid(q, b))),
        "/api/thread/teacher": staff(lambda q, b: hub.thread(_int(q.get("student_id")), tid(q, b))),
        "/api/announce": staff(lambda q, b: hub.post_announcement(tid(q, b), _int(b.get("section_id")), b.get("title", ""), b.get("body", ""))),
        "/api/conference/teacher": staff(lambda q, b: hub.conferences(teacher_id=tid(q, b))),
        "/api/roster": staff(lambda q, b: hub.roster_day(q.get("day") or hub.school_day(), _int(q.get("grade_level")))),
        "/api/attendance/mark": staff(lambda q, b: hub.mark(_int(b.get("student_id")), b.get("day", ""), b.get("status", ""), b.get("note", ""), hub.teacher_name(tid(q, b)))),
        "/api/attendance/markall": staff(lambda q, b: hub.mark_all(b.get("day", ""), _int(b.get("grade_level")), b.get("status", "P"), hub.teacher_name(tid(q, b)))),
        "/api/attendance/summary": staff(lambda q, b: hub.attendance_summary(q.get("day") or hub.school_day())),
        # school office (principal and registrar)
        "/api/dashboard": admin(lambda q, b: hub.dashboard()),
        "/api/students": staff(lambda q, b: hub.students(q.get("q", ""), _int(q.get("grade_level")), q.get("status", ""), bool(q.get("risk")))),
        "/api/student/save": admin(lambda q, b: hub.save_student(b, _int(b.get("id")) or None)),
        "/api/enroll": admin(lambda q, b: hub.enroll(_int(b.get("student_id")), _int(b.get("section_id")))),
        "/api/drop": admin(lambda q, b: hub.drop(_int(b.get("student_id")), _int(b.get("section_id")))),
        "/api/open-sections": staff(lambda q, b: hub.open_sections(_int(q.get("student_id")))),
        "/api/teachers": admin(lambda q, b: hub.teachers()),
        "/api/schedule/master": staff(lambda q, b: hub.master_schedule()),
        "/api/terms": staff(lambda q, b: hub.terms()),
        "/api/term/close": admin(lambda q, b: hub.close_term(_int(b.get("id")), hub.teacher_name(tid(q, b)))),
        "/api/term/release": admin(lambda q, b: hub.release_cards(_int(b.get("id")), hub.teacher_name(tid(q, b)))),
        "/api/cards/build": admin(lambda q, b: hub.build_cards(_int(b.get("id")), hub.teacher_name(tid(q, b)))),
        "/api/honor": staff(lambda q, b: hub.honor_roll(_int(q.get("term_id")))),
        "/api/reports": admin(lambda q, b: hub.reports()),
        "/api/settings": staff(lambda q, b: hub.get_settings()),
        "/api/settings/save": admin(lambda q, b: hub.save_settings(b)),
        "/api/scale/save": admin(lambda q, b: hub.save_scale(b.get("rows", []))),
        "/api/activity": admin(lambda q, b: hub.activity()),
    }
    return routes
