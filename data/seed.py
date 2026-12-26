"""Sample data for ClassBook: 168 students, 28 teachers, 252 classes over three terms, about 25,000 scores.

Run alone to build a database:  python data/seed.py [path]
"""

from __future__ import annotations

import os
import random
import sys
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.database import Database  # noqa: E402

FIRST_F = ["Amira", "Layla", "Sara", "Nour", "Mariam", "Hana", "Salma", "Yasmin", "Emma", "Olivia", "Sofia", "Ava", "Mia", "Zoe", "Chloe", "Aisha", "Lina", "Dina", "Farah", "Jana", "Maya", "Ella", "Nora", "Rana"]
FIRST_M = ["Omar", "Youssef", "Karim", "Adam", "Ziad", "Hassan", "Tarek", "Ali", "Noah", "Liam", "Lucas", "Ethan", "Leo", "Max", "Ryan", "Mostafa", "Khaled", "Samir", "Ibrahim", "Hamza", "Amr", "Sami", "Eli", "Jad"]
LAST = ["Hassan", "Mahmoud", "Farouk", "Nasser", "Saleh", "Haddad", "Khalil", "Mansour", "Rizk", "Fahmy", "Morgan", "Bennett", "Carter", "Reyes", "Nguyen", "Patel", "Kim", "Schmidt", "Rossi", "Silva", "Ortiz", "Brooks", "Ahmed", "Younes", "Sabry", "Gad", "Hussein", "Tawfik"]
TEACHER_FIRST = ["Maha", "Walid", "Dalia", "Sherif", "Heba", "Magdy", "Rania", "Tamer", "Nadia", "Hesham", "Laura", "David", "Grace", "Peter", "Helen", "Marco", "Irene", "Paul", "Anna", "Victor", "Nelly", "Samy", "Noha", "Fady", "Sally", "Adel", "Mona", "Raouf"]
DEPTS = ["Mathematics", "English", "Science", "Social Studies", "World Languages", "Arts and PE", "Technology"]
SCALE = [("A", 90, 4.0, "#2D9D5B"), ("B", 80, 3.0, "#0C9ED9"), ("C", 70, 2.0, "#E0A800"), ("D", 60, 1.0, "#F06A32"), ("F", 0, 0.0, "#CC2256")]
PERIODS = [("Period 1", "08:00", "08:50"), ("Period 2", "08:55", "09:45"), ("Period 3", "09:50", "10:40"), ("Period 4", "11:20", "12:10"), ("Period 5", "12:15", "13:05"), ("Period 6", "13:10", "14:00")]
# six courses per grade: (name, subject, level)
CURR = {
    6: [("Mathematics 6", "Mathematics", "standard"), ("English Language Arts 6", "English", "standard"), ("Life Science 6", "Science", "standard"), ("World Geography", "Social Studies", "standard"), ("Spanish Exploratory", "World Languages", "standard"), ("Art and Design 6", "Arts and PE", "standard")],
    7: [("Pre-Algebra", "Mathematics", "standard"), ("English Language Arts 7", "English", "standard"), ("Earth Science", "Science", "standard"), ("Ancient Civilizations", "Social Studies", "standard"), ("Spanish I", "World Languages", "standard"), ("Physical Education 7", "Arts and PE", "standard")],
    8: [("Algebra I", "Mathematics", "honors"), ("English Language Arts 8", "English", "standard"), ("Physical Science", "Science", "standard"), ("US History I", "Social Studies", "standard"), ("Spanish II", "World Languages", "standard"), ("Computer Science 8", "Technology", "standard")],
    9: [("Geometry", "Mathematics", "standard"), ("English 9", "English", "standard"), ("Biology", "Science", "standard"), ("World History", "Social Studies", "standard"), ("Spanish III", "World Languages", "standard"), ("Physical Education 9", "Arts and PE", "standard")],
    10: [("Algebra II", "Mathematics", "honors"), ("English 10", "English", "honors"), ("Chemistry", "Science", "standard"), ("Modern History", "Social Studies", "standard"), ("French I", "World Languages", "standard"), ("Digital Art", "Arts and PE", "standard")],
    11: [("Pre-Calculus", "Mathematics", "honors"), ("AP English Language", "English", "ap"), ("Physics", "Science", "honors"), ("AP US History", "Social Studies", "ap"), ("French II", "World Languages", "standard"), ("Computer Science", "Technology", "standard")],
    12: [("AP Calculus AB", "Mathematics", "ap"), ("AP English Literature", "English", "ap"), ("AP Physics 1", "Science", "ap"), ("Economics", "Social Studies", "standard"), ("Psychology", "Social Studies", "honors"), ("Music Ensemble", "Arts and PE", "standard")],
}
SUBJ_COLOR = {"Mathematics": "#2D7EC2", "English": "#8952A1", "Science": "#00AE91", "Social Studies": "#F06A32", "World Languages": "#CC2256", "Arts and PE": "#F4B41D", "Technology": "#0C9ED9"}
CATS = {"default": [("Homework", 20, 1), ("Quizzes", 25, 0), ("Tests", 35, 0), ("Projects", 20, 0)], "pe": [("Participation", 40, 0), ("Skills", 30, 0), ("Fitness tests", 30, 0)]}
CAT_COLORS = {"Homework": "#00B6EF", "Quizzes": "#F4B41D", "Tests": "#CC2256", "Projects": "#8952A1", "Participation": "#00AE91", "Skills": "#F06A32", "Fitness tests": "#2D7EC2"}
TITLES = {
    "Homework": ["Worksheet {n}", "Reading notes {n}", "Practice set {n}", "Problem set {n}", "Journal entry {n}"],
    "Quizzes": ["Quiz {n}", "Check-in quiz {n}", "Vocabulary quiz {n}", "Pop quiz {n}"],
    "Tests": ["Unit {n} test", "Midterm check {n}", "Chapter {n} exam"],
    "Projects": ["Project {n}: research report", "Project {n}: group presentation", "Lab write-up {n}", "Portfolio piece {n}"],
    "Participation": ["Class participation week {n}", "Teamwork week {n}"], "Skills": ["Skills check {n}", "Technique review {n}"], "Fitness tests": ["Fitness test {n}", "Endurance run {n}"],
}
STANDARDS = {"Mathematics": [("M1", "Solve equations and inequalities"), ("M2", "Interpret functions and graphs"), ("M3", "Reason with ratios and proportions"), ("M4", "Model with geometry")],
             "English": [("E1", "Cite textual evidence"), ("E2", "Write arguments with claims"), ("E3", "Analyse theme and tone"), ("E4", "Use conventions of standard English")]}
INCIDENTS = [("praise", "Helped a classmate understand the lesson"), ("praise", "Outstanding effort on the unit project"), ("praise", "Led the group discussion"), ("minor", "Late to class without a pass"), ("minor", "Phone out during the lesson"), ("minor", "Talking during the quiz review"), ("major", "Copied homework from another student"), ("praise", "Volunteered at the school fair"), ("minor", "Forgot lab safety goggles")]
MSGS = [("guardian", "Hello, could you tell me what {s} can do to raise the grade before the end of term?"), ("teacher", "Thank you for writing. {s} would gain most from finishing every homework on time and coming to the Thursday help session."),
        ("guardian", "Thank you, we will make sure of that. Is there a retake for the last quiz?"), ("teacher", "Yes, a retake is open until Friday. I will put it on the portal."), ("student", "Can I hand in the project one day late?"), ("teacher", "Yes, with the normal late penalty. Please send it by Monday.")]


def seed(path: str) -> None:
    rnd = random.Random(2026)
    db = Database(path)
    db.init_schema()
    c = db.connect()
    today = date.today()

    def x(sql: str, args: tuple | list = ()) -> int:
        return int(c.execute(sql, args).lastrowid or 0)

    # ---------------------------------------------------------------- terms, scale, periods, rooms
    q2s = today - timedelta(days=27)
    q1s = q2s - timedelta(days=70)
    terms = [("Quarter 1", q1s, q2s - timedelta(days=1), 1), ("Quarter 2", q2s, q2s + timedelta(days=87), 0), ("Quarter 3", q2s + timedelta(days=91), q2s + timedelta(days=170), 0)]
    year = f"{q1s.year}-{q1s.year + 1}" if q1s.month >= 8 else f"{q1s.year - 1}-{q1s.year}"
    tids = [x("INSERT INTO terms (name, start_day, end_day, closed, year) VALUES (?,?,?,?,?)", (n, a.isoformat(), b.isoformat(), cl, year)) for n, a, b, cl in terms]
    for L, m, g, col in SCALE:
        x("INSERT INTO grade_scale VALUES (?,?,?,?)", (L, m, g, col))
    pids = [x("INSERT INTO periods (name, start_time, end_time) VALUES (?,?,?)", p) for p in PERIODS]
    rooms = [x("INSERT INTO rooms (name, kind, seats) VALUES (?,?,?)", (f"Room {100 + i}" if i < 24 else f"Lab {i - 23}", "classroom" if i < 24 else "lab", 30)) for i in range(28)]
    for k, v in {"school_name": "Nile Valley High School", "default_late_penalty": "10", "default_late_cap": "50", "at_risk_pct": "70", "allow_over": "0"}.items():
        x("INSERT INTO settings VALUES (?,?)", (k, v))

    # ---------------------------------------------------------------- teachers (two administrators first)
    tids_t = []
    x("INSERT INTO teachers (name, email, department, role) VALUES (?,?,?,?)", ("Dr. Laila Mostafa", "principal@nilevalley.example", "Administration", "admin"))
    x("INSERT INTO teachers (name, email, department, role) VALUES (?,?,?,?)", ("Mr. Hossam Adel", "registrar@nilevalley.example", "Administration", "admin"))
    for i, fn in enumerate(TEACHER_FIRST):
        ln = LAST[(i * 3) % len(LAST)]
        tids_t.append(x("INSERT INTO teachers (name, email, department, role) VALUES (?,?,?,?)", (f"{'Mr.' if i % 2 else 'Ms.'} {fn} {ln}", f"{fn.lower()}.{ln.lower()}@nilevalley.example", DEPTS[i % len(DEPTS)], "teacher")))

    # ---------------------------------------------------------------- courses and standards
    course_ids: dict[tuple[int, int], int] = {}
    std_ids: dict[int, list[int]] = {}
    for g, lst in CURR.items():
        for j, (name, subj, lvl) in enumerate(lst):
            cid = x("INSERT INTO courses (code, name, subject, level, credits, grade_level, color) VALUES (?,?,?,?,?,?,?)", (f"{subj[:3].upper()}{g}{j}", name, subj, lvl, 1.0 if subj != "Arts and PE" else 0.5, g, SUBJ_COLOR[subj]))
            course_ids[(g, j)] = cid
            std_ids[cid] = [x("INSERT INTO standards (course_id, code, title) VALUES (?,?,?)", (cid, code, t)) for code, t in STANDARDS.get(subj, [])]

    # ---------------------------------------------------------------- students and guardians
    students: list[tuple[int, int]] = []
    for g in range(6, 13):
        for k in range(24):
            sex = "F" if k % 2 == 0 else "M"
            fn = rnd.choice(FIRST_F if sex == "F" else FIRST_M)
            ln = rnd.choice(LAST)
            birth = date(today.year - (g + 6) - (1 if today.month < 9 else 0), rnd.randint(1, 12), rnd.randint(1, 28))
            sid = x("INSERT INTO students (code, name, birth, sex, grade_level, homeroom, email, phone, address, advisor_id, notes) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (f"S26{len(students) + 1:04d}", f"{fn} {ln}", birth.isoformat(), sex, g, f"{g}{'AB'[k % 2]}", f"{fn.lower()}.{ln.lower()}{len(students) + 1}@students.nilevalley.example", f"+20 100 {rnd.randint(1000000, 9999999)}", f"{rnd.randint(1, 90)} Garden Street", tids_t[(g + k) % len(tids_t)], ""))
            students.append((sid, g))
            gid = x("INSERT INTO guardians (name, email, phone, relation) VALUES (?,?,?,?)", (f"{rnd.choice(FIRST_M if k % 3 else FIRST_F)} {ln}", f"parent{sid}@example.com", f"+20 122 {rnd.randint(1000000, 9999999)}", "father" if k % 3 else "mother"))
            x("INSERT INTO student_guardians VALUES (?,?,?)", (sid, gid, 1))

    # ---------------------------------------------------------------- sections (14 per period -> 28 teachers, none double-booked)
    sec_of: dict[tuple[int, int, int, int], int] = {}      # (term index, grade, course j, shift) -> section id
    for ti, term_id in enumerate(tids):
        count = [0] * 6
        for g in range(6, 13):
            for j in range(6):
                for shift in (0, 1):
                    p = (j + shift) % 6
                    k = count[p]; count[p] += 1
                    teacher = tids_t[(k + 14 * (p % 2)) % len(tids_t)]
                    cid = course_ids[(g, j)]
                    sid = x("INSERT INTO sections (course_id, teacher_id, term_id, period_id, room_id, name, capacity, late_penalty, late_cap, missing_floor) VALUES (?,?,?,?,?,?,?,?,?,?)",
                            (cid, teacher, term_id, pids[p], rooms[(g * 4 + j * 2 + shift + ti) % len(rooms)], f"{CURR[g][j][0]} - {'A' if shift == 0 else 'B'}", 28, 10, 50, 0))
                    sec_of[(ti, g, j, shift)] = sid
                    pe = CURR[g][j][1] == "Arts and PE" and "Physical" in CURR[g][j][0]
                    for nm, w, d in CATS["pe" if pe else "default"]:
                        x("INSERT INTO categories (section_id, name, weight, drop_lowest, color) VALUES (?,?,?,?,?)", (sid, nm, w, d, CAT_COLORS[nm]))

    # ---------------------------------------------------------------- enrolments
    ability = {sid: min(max(rnd.gauss(84, 9), 40), 99) for sid, _ in students}
    shift_of = {sid: (0 if i % 2 == 0 else 1) for i, (sid, _) in enumerate(students)}
    for sid, g in students:
        for ti in range(3):
            for j in range(6):
                x("INSERT INTO enrollments (student_id, section_id) VALUES (?,?)", (sid, sec_of[(ti, g, j, shift_of[sid])]))

    # ---------------------------------------------------------------- the principal also teaches
    # Dr. Laila Mostafa is teacher 1 and is the demo's signed-in account. Give her two Grade 12
    # sections in the open term, so the teacher door opens on real classes, students and a
    # grading queue instead of a dashboard full of zeros.
    for key in ((1, 12, 0, 0), (1, 12, 3, 0)):
        c.execute("UPDATE sections SET teacher_id = 1 WHERE id = ?", (sec_of[key],))

    # ---------------------------------------------------------------- assignments and scores (terms 1 and 2)
    def make_scores(term_index: int, closed: bool) -> None:
        term = terms[term_index]
        start, end = term[1], term[2]
        span = (min(end, today) - start).days
        for sec in c.execute("SELECT s.id, s.course_id FROM sections s WHERE s.term_id = ?", (tids[term_index],)).fetchall():
            cats = c.execute("SELECT id, name FROM categories WHERE section_id = ?", (sec[0],)).fetchall()
            studs = [r[0] for r in c.execute("SELECT student_id FROM enrollments WHERE section_id = ?", (sec[0],)).fetchall()]
            n_asg = 15 if closed else 12
            titles_n: dict[str, int] = {}
            for a in range(n_asg):
                cat = cats[a % len(cats)] if a % 5 != 4 else cats[min(2, len(cats) - 1)]
                titles_n[cat[1]] = titles_n.get(cat[1], 0) + 1
                due = start + timedelta(days=int(span * (a + 1) / (n_asg + (0 if closed else 3))) if closed else int(span * (a + 1) / 10))
                if not closed and a >= 10:
                    due = today + timedelta(days=(a - 9) * 4 - 1) if a == 10 else today + timedelta(days=9)
                    due = min(due, end)
                pts = {"Homework": 10, "Quizzes": 20, "Tests": 50, "Projects": 40, "Participation": 10, "Skills": 20, "Fitness tests": 25}[cat[1]]
                extra = 1 if (a == 7 and not closed) or (closed and a == 14 and rnd.random() < 0.3) else 0
                title = rnd.choice(TITLES[cat[1]]).format(n=titles_n[cat[1]])
                published = 0 if (not closed and a == n_asg - 1) else 1
                if extra:
                    pts = 5
                    title = "Extra credit: " + title.split(":")[0]
                aid = x("INSERT INTO assignments (section_id, category_id, title, description, due_day, points, extra_credit, published) VALUES (?,?,?,?,?,?,?,?)",
                        (sec[0], cat[0], title, "Complete and submit on the portal." if cat[1] != "Tests" else "Covers the whole unit.", due.isoformat(), pts, extra, published))
                if due > today or not published:
                    continue
                recent = (today - due).days <= 2 and not closed
                for sid in studs:
                    if recent and rnd.random() < 0.55:
                        continue                                    # still in the teacher's to-grade queue
                    base = ability[sid] + rnd.gauss(0, 7) - (2 if cat[1] == "Tests" else 0)
                    roll = rnd.random()
                    if roll < 0.018 + (0.04 if ability[sid] < 66 else 0):
                        c.execute("INSERT INTO scores (assignment_id, student_id, points, flag, days_late, comment, graded_at) VALUES (?,?,?,?,?,?,?)", (aid, sid, None, "missing", 0, "", f"{due.isoformat()}T16:00:00"))
                    elif roll < 0.012 + 0.018 + (0.04 if ability[sid] < 66 else 0):
                        c.execute("INSERT INTO scores (assignment_id, student_id, points, flag, days_late, comment, graded_at) VALUES (?,?,?,?,?,?,?)", (aid, sid, None, "exempt", 0, "", f"{due.isoformat()}T16:00:00"))
                    else:
                        pct = min(max(base, 20), 100 if not extra else 115)
                        pv = round(pts * pct / 100 * 2) / 2
                        late = rnd.random() < 0.05
                        cm = rnd.choice(["", "", "", "Good work.", "Show your steps.", "Excellent reasoning.", "Check the units.", "Please see me about this."]) if cat[1] != "Tests" else ""
                        c.execute("INSERT INTO scores (assignment_id, student_id, points, flag, days_late, comment, graded_at) VALUES (?,?,?,?,?,?,?)", (aid, sid, pv, "late" if late else "", rnd.randint(1, 3) if late else 0, cm, f"{min(due + timedelta(days=2), today).isoformat()}T10:00:00"))

    make_scores(0, True)
    make_scores(1, False)

    # The principal's two classes have just handed in their latest test and none of it is
    # graded yet, so the teacher door opens on a real grading queue rather than zeros.
    for (sec_id,) in c.execute("SELECT id FROM sections WHERE teacher_id = 1").fetchall():
        row = c.execute(
            "SELECT id FROM assignments WHERE section_id = ? AND published = 1 AND due_day <= ? ORDER BY due_day DESC, id DESC LIMIT 1",
            (sec_id, today.isoformat()),
        ).fetchone()
        if row:
            c.execute("DELETE FROM scores WHERE assignment_id = ?", (row[0],))

    # ---------------------------------------------------------------- mastery
    for sid, g in students:
        for j in range(2):
            for std in std_ids[course_ids[(g, j)]]:
                for off in (40, 12):
                    lv = int(min(4, max(1, round((ability[sid] - 50) / 15 + rnd.gauss(0, 0.6) + (0.3 if off == 12 else 0)))))
                    c.execute("INSERT OR IGNORE INTO mastery (student_id, standard_id, level, day) VALUES (?,?,?,?)", (sid, std, lv, (today - timedelta(days=off)).isoformat()))

    # ---------------------------------------------------------------- attendance for school days of the last 70 days
    for sid, _ in students:
        tough = rnd.random() < 0.08
        for k in range(70, -1, -1):
            d = today - timedelta(days=k)
            if d.weekday() >= 5 or (k == 0 and rnd.random() < 0.0):
                continue
            r = rnd.random()
            miss = 0.2 if tough else 0.03
            st = "A" if r < miss else "T" if r < miss + 0.025 else "E" if r < miss + 0.04 else "P"
            if k == 0 and rnd.random() < 0.3:
                continue                                           # today is not fully taken yet
            c.execute("INSERT INTO attendance (student_id, day, period_id, status, note) VALUES (?,?,?,?,?)", (sid, d.isoformat(), None, st, "Flu" if st == "E" else ""))

    # ---------------------------------------------------------------- incidents, messages, announcements, conferences
    for _ in range(130):
        sid, g = rnd.choice(students)
        kind, title = rnd.choice(INCIDENTS)
        c.execute("INSERT INTO incidents (student_id, teacher_id, day, kind, title, detail, points) VALUES (?,?,?,?,?,?,?)", (sid, rnd.choice(tids_t), (today - timedelta(days=rnd.randint(0, 60))).isoformat(), kind, title, "", {"praise": 2, "minor": -1, "major": -3}[kind]))
    for n in range(8):
        sid, g = students[n * 9 % len(students)]
        tid = c.execute("SELECT teacher_id FROM sections WHERE id = ?", (sec_of[(1, g, 0, shift_of[sid])],)).fetchone()[0]
        nm = c.execute("SELECT name FROM students WHERE id = ?", (sid,)).fetchone()[0].split()[0]
        for k, (who, body) in enumerate(MSGS[: 4 + n % 3]):
            c.execute("INSERT INTO messages (student_id, teacher_id, sender, body, at, seen) VALUES (?,?,?,?,?,?)", (sid, tid, who, body.format(s=nm), (datetime.now() - timedelta(days=n, hours=6 - k)).strftime("%Y-%m-%dT%H:%M:%S"), 1 if who == "teacher" or k < 2 else 0))
    for title, body in [("Parent-teacher conferences", "Booking is open on the portal for next week. Pick any free time with your child's teachers."), ("Midterm exams start in three weeks", "Review sheets will be posted in every class by Friday."), ("School photo day", "Photos are taken on Wednesday. Wear the school sweater."),
                        ("Science fair entries", "Bring your project outline to the lab by the end of the month."), ("Quarter 1 report cards are out", "You can read them under Report cards. Contact your advisor with questions."), ("Winter concert", "The music department invites families to the winter concert in the main hall.")]:
        c.execute("INSERT INTO announcements (section_id, author, title, body, at, audience) VALUES (?,?,?,?,?,?)", (None, "Dr. Laila Mostafa", title, body, (datetime.now() - timedelta(days=rnd.randint(0, 20))).strftime("%Y-%m-%dT%H:%M:%S"), "all"))
    for g in range(6, 13):
        for j in range(2):
            sec = c.execute("SELECT teacher_id FROM sections WHERE id = ?", (sec_of[(1, g, j, 0)],)).fetchone()
            c.execute("INSERT INTO announcements (section_id, author, title, body, at, audience) VALUES (?,?,?,?,?,?)", (sec_of[(1, g, j, 0)], c.execute("SELECT name FROM teachers WHERE id = ?", (sec[0],)).fetchone()[0], "Help session on Thursday", "I am in my room after school on Thursday for anyone who wants help.", (datetime.now() - timedelta(days=rnd.randint(0, 10))).strftime("%Y-%m-%dT%H:%M:%S"), "all"))
    c.commit()

    # ---------------------------------------------------------------- Quarter 1 report cards (built by the logic, released)
    from logic.hub import ClassBookHub
    hub = ClassBookHub(db)
    hub.build_cards(tids[0], "Registrar")
    c.execute("UPDATE report_cards SET released = 1 WHERE term_id = ?", (tids[0],))
    # one pending conference or two
    days = hub.conference_days()
    for k, (sid, g) in enumerate(students[:4]):
        tid = c.execute("SELECT teacher_id FROM sections WHERE id = ?", (sec_of[(1, g, 1, shift_of[sid])],)).fetchone()[0]
        c.execute("INSERT OR IGNORE INTO conferences (student_id, teacher_id, day, slot, status, note) VALUES (?,?,?,?,?,?)", (sid, tid, days[k % 2], "15:%02d" % (15 * (k % 4)), "booked", "Progress in English"))
    c.execute("INSERT INTO activity_log (at, actor, action, detail) VALUES (?,?,?,?)", (datetime.now().strftime("%Y-%m-%dT%H:%M:%S"), "Registrar", "term closed", "Quarter 1 closed, report cards released"))
    c.commit()
    db.close()


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else Database().path
    if os.path.exists(target):
        os.remove(target)
    seed(target)
    print("Seeded", target)
