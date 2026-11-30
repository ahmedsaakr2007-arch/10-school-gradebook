"""Regenerate the four ClassBook diagrams (needs Graphviz `dot` and matplotlib).

    python docs/make_diagrams.py
"""

from __future__ import annotations

import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "DejaVu Sans"
HEAD = f'bgcolor="white"; node [fontname="{FONT}", fontsize=11]; edge [fontname="{FONT}", fontsize=9, color="#54657a"];'

USE_CASE = f"""digraph usecase {{ rankdir=LR; {HEAD}
  tea [label="Teacher", shape=box, style="rounded,filled", fillcolor="#E4F5FC"];
  stu [label="Student or parent", shape=box, style="rounded,filled", fillcolor="#E6E6E6"];
  off [label="School office", shape=box, style="rounded,filled", fillcolor="#DCE8F5"];
  node [shape=ellipse, style=filled, fillcolor="white", color="#006FB8"];
  a1 [label="Enter scores in the gradebook"]; a2 [label="Take attendance"]; a3 [label="Record mastery and conduct"]; a4 [label="Message and hold conferences"];
  node [color="#00AE91"];
  b1 [label="See grades and due work"]; b2 [label="Read report cards"]; b3 [label="Message teachers, book conferences"];
  node [color="#00427C"];
  c1 [label="Enrol and schedule"]; c2 [label="Close terms, release cards"]; c3 [label="Honor roll and reports"];
  tea -> a1; tea -> a2; tea -> a3; tea -> a4; stu -> b1; stu -> b2; stu -> b3; off -> c1; off -> c2; off -> c3;
}}"""

DATA_FLOW = f"""digraph dfd {{ rankdir=LR; {HEAD}
  user [label="Teacher, student, parent or office", shape=box];
  web [label="Browser app\\n(HTML, CSS, JS)", shape=ellipse, style=filled, fillcolor="#E4F5FC"];
  api [label="JSON API", shape=ellipse, style=filled, fillcolor="#E6E6E6"];
  hub [label="ClassBookHub\\nrules G1-G20", shape=ellipse, style=filled, fillcolor="#DCE8F5"];
  db [label="SQLite\\n24 tables", shape=cylinder, style=filled, fillcolor="#E3F1DA"];
  user -> web [label="clicks"]; web -> api [label="fetch"]; api -> hub [label="call"]; hub -> db [label="SQL"]; db -> hub; hub -> api; api -> web [label="JSON"];
}}"""

ACTIVITY = f"""digraph act {{ rankdir=TB; {HEAD} node [shape=box, style="rounded,filled", fillcolor="white", color="#006FB8"];
  subgraph cluster_u {{ label="Teacher and office"; style=filled; fillcolor="#F4F4F4"; a1 [label="Create assignment"]; a2 [label="Enter scores"]; a3 [label="Publish"]; a4 [label="Close the term"]; a5 [label="Release report cards"]; }}
  subgraph cluster_s {{ label="System"; style=filled; fillcolor="#E4F5FC"; b1 [label="G7: weights add to 100"]; b2 [label="G1-G6: grade engine"]; b3 [label="G19: students see it, counted"]; b4 [label="G14: scores locked, cards built"]; b5 [label="G20: visible to families"]; }}
  a1 -> b1 -> a2 -> b2 -> a3 -> b3 -> a4 -> b4 -> a5 -> b5;
}}"""

def render_dot(name: str, src: str) -> None:
    path = os.path.join(HERE, name + ".dot")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(src)
    subprocess.run(["dot", "-Tpng", "-Gdpi=130", path, "-o", os.path.join(HERE, name + ".png")], check=True)


def sequence() -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    actors = ["Teacher", "Browser", "API", "ClassBookHub", "SQLite"]
    msgs = [(0, 1, "type 85% in a cell"), (1, 2, "POST /api/score"), (2, 3, "set_score()"), (3, 4, "check own section, term open (G11, G14)"), (4, 3, "ok"), (3, 4, "INSERT or UPDATE scores"), (3, 3, "recompute grade (G1-G6)"), (3, 2, "new grade"), (2, 1, "JSON"), (1, 0, "cell and grade update")]
    fig, ax = plt.subplots(figsize=(11, 7))
    for i, a in enumerate(actors):
        ax.text(i, 0.3, a, ha="center", fontsize=11, bbox=dict(boxstyle="round", fc="#E4F5FC", ec="#006FB8"))
        ax.plot([i, i], [0, -len(msgs) - 0.5], color="#9ca3af", lw=1, ls="--")
    for n, (a, b, t) in enumerate(msgs):
        y = -n - 0.5
        ax.annotate("", xy=(b, y), xytext=(a, y), arrowprops=dict(arrowstyle="->", color="#006FB8"))
        ax.text((a + b) / 2, y + 0.1, t, ha="center", fontsize=9)
    ax.set_xlim(-0.5, 4.5)
    ax.set_ylim(-len(msgs) - 1, 1)
    ax.axis("off")
    fig.savefig(os.path.join(HERE, "03-sequence-diagram.png"), dpi=130, bbox_inches="tight")


if __name__ == "__main__":
    render_dot("01-use-case-diagram", USE_CASE)
    render_dot("02-activity-diagram", ACTIVITY)
    render_dot("04-data-flow-diagram", DATA_FLOW)
    sequence()
