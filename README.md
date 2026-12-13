# ClassBook

A gradebook and student information system for one school: teachers keep the marks, the office keeps the records, and students and parents see their own grades. One Python file, one SQLite database, no accounts to sign up for.

- **The scoresheet** is the grade grid: students down, assignments across, a running grade for each student. Click a cell and type: a number for points, `m` for missing, `x` for exempt, `i` for incomplete, `8l2` for 8 points two days late, `85%` for a percentage. Enter saves and moves down.
- **Grade setup** is the one place a class grade is decided: the formula (weighted by category, or total points), how missing work counts (zero, half, or left out of the total), and the late penalty with its cap. The categories and their weights are listed there, and edited there.
- **Every cell carries its flag** - late, missing, exempt, incomplete, absent - and the total follows the rules set in grade setup.
- **A report for each student in each class**: every assignment with its score and percentage, every category average with its weight, the calculated grade and the final one, and a card that says how the grade was worked out. The report prints.
- **Export** the class sheet to CSV from the scoresheet.
- Around it: attendance, conduct, conferences, messages, report cards, honor roll, standards mastery, enrolment and the term rollover.

The database that ships with the app is made-up sample data for a fictional school: invented names, invented marks, 12 students to a class. Nothing in it is a real student, and no real school is described.

| Screenshot | What it shows |
| --- | --- |
| ![The scoresheet](docs/screenshots/01-grade-grid.png) | The grade grid: students down, assignments across, the running grade per student |
| ![Grade setup](docs/screenshots/02-grade-setup.png) | Grade setup: the formula, the missing and late rules, the category weights |
| ![A student report](docs/screenshots/03-student-report.png) | One student in one class: every assignment, every category average, the final grade |

![The scoresheet at phone width: the grid scrolls inside its own box, the summary cards go two up](docs/screenshots/04-grade-grid-phone.png)

---

## Desktop window

`python app.py` opens the app in a window of its own, never in a browser tab:

1. **pywebview** - a real desktop window (WebView2 on Windows). Install it once with
   `pip install pywebview`. The app still runs without it.
2. **Microsoft Edge or Google Chrome in app mode** - a window with no tabs and no
   address bar, used when pywebview is not installed.
3. **Your default browser** - the last resort, so the app always opens.

The server picks a free port every time, so all the projects can run at the same
time. Closing the window stops the server.

| Switch | What it does |
|---|---|
| `python app.py` | open the app window (the normal way) |
| `python app.py --browser` | use the default browser instead of a window |
| `python app.py --no-window` | serve only, open nothing (tests, servers) |
| `python app.py --check` | build everything and exit |

Building the .exe with auto-py-to-exe: **One File**, **Window Based**, Script
Location `app.py`, Additional Files `web` -> `web` and `data` -> `data`, an icon of your own
(this repository does not ship one), and in Advanced -> Hidden Imports add `webview`,
`webview.platforms.winforms`, `webview.platforms.edgechromium`, `clr` and
`clr_loader`. PyInstaller's bundled hooks then copy the WebView2 and .NET files
by themselves.

## Diagrams

The four design diagrams for the project, drawn before the build, are in `docs/`:

![Use case diagram](docs/01-use-case-diagram.png)
![Activity diagram](docs/02-activity-diagram.png)
![Sequence diagram](docs/03-sequence-diagram.png)
![Data flow diagram](docs/04-data-flow-diagram.png)

## Licence

MIT, in [LICENSE](LICENSE).
