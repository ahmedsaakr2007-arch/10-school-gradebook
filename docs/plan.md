# Plan (ClassBook, school gradebook)

## Users
| User | What they do |
| --- | --- |
| Teacher | Builds categories and assignments, types scores into the gradebook, takes attendance, records mastery and conduct, messages families, holds conferences, posts announcements |
| Student or parent | Sees grades by class, what is due, attendance, report cards, schedule, messages, books a conference |
| School office (principal, registrar) | Enrols students, builds the master schedule, closes terms, builds and releases report cards, honor roll, reports, settings, activity log |

## Look
Modelled on PowerSchool and its 2025 brand guide: Cyan #00B6EF, Blue #006FB8, Navy #00427C, Deep navy #262C5A, Light Cyan #E4F5FC, Cloud #F4F4F4, with teal #00AE91, green #73C26F, orange #F06A32, yellow #F4B41D, magenta #CC2256 and purple #8952A1 as category colours. Navy sidebar for staff, top bar for students and parents, a spreadsheet style gradebook. Dark mode uses lighter navy surfaces so the brand colours stay visible. Light backgrounds carry dark text, dark backgrounds light text.

## Rules (G1-G20)
See README section 3. Enforced in logic/core.py, gradebook.py, sis.py and hub.py, covered by tests/test_hub.py.

## Data (24 tables)
terms, grade_scale, periods, rooms, courses, teachers, students, guardians, student_guardians, sections, enrollments, categories, assignments, scores, standards, mastery, attendance, incidents, report_cards, announcements, messages, conferences, settings, activity_log.

## Demo data
First run builds 168 students, 30 teachers, 252 sections over 3 terms, about 25,000 scores, 2,268 assignments, attendance, conduct notes, messages, conferences, mastery and released Quarter 1 report cards.

## Pages
Teacher: Today, My classes, Gradebook (inline editing, keyboard shortcuts), Assignments, Mastery, Attendance, Students and student file, Conduct, Messages, Conferences, Announcements. Office: Dashboard, Enrolment, Master schedule, Terms and report cards, Reports, Honor roll, Settings, Activity. Student and parent: Home, Classes, Class, Assignments, Attendance, Report cards, Schedule, Messages, Conferences.
