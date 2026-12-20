"""A MITOS procedure as a diagram, in BPMN notation.

MITOS publishes the steps of a procedure as a list in which some steps are
alternatives that follow another. ``flow`` turns that list into the control
flow the generator follows (``generate.walk``), and ``dot`` draws it with
the BPMN signs for it: a start and an end event, a task per step and an
exclusive gateway where there is a choice. The drawing is Graphviz text,
which the app renders in the browser; nothing is installed for it.

MITOS draws its own BPMN diagram of every procedure, with the documents
each step needs: ``mitos_bpmn_url`` gives its address.
"""
from __future__ import annotations

import textwrap

from generate import failure_branches, step_tree

FAILURE = "#b91c1c"      # the border of an alternative the generator counts as a failure
_TASK = "#1e3a5f"
_BRANCH = "#475569"


def flow(steps: list) -> list:
    """The control flow of a step tree, as (from, to) pairs of step numbers,
    with "start" and "end".

    The first main-line step follows the start. After a step come its
    alternatives when it has any, else the next main-line step, else the
    end. A step that ends the procedure goes to the end. Only steps that can
    be reached from the start are part of the flow: MITOS sometimes lists
    steps after one that always ends the procedure (see ``unreached``).
    """
    edges = _edges(steps)
    reached = {"start"}
    for _ in range(len(steps) + 1):
        reached |= {b for a, b in edges if a in reached}
    return [(a, b) for a, b in edges if a in reached]


def unreached(steps: list) -> list:
    """The numbers of the published steps that no path from the start reaches."""
    reached = {b for _, b in flow(steps)}
    return sorted(s["n"] for s in steps if s["n"] not in reached)


def _edges(steps: list) -> list:
    """What follows each step, reachable or not."""
    main, children = step_tree(steps)
    out = [("start", main[0]["n"])] if main else [("start", "end")]
    for s in sorted(steps, key=lambda s: s["n"]):
        kids = [] if s["exit"] else children.get(s["n"], [])
        if s["exit"]:
            out.append((s["n"], "end"))
        elif kids:
            out += [(s["n"], k["n"]) for k in kids]
        else:
            after = next((m["n"] for m in main if m["n"] > s["n"]), None)
            out.append((s["n"], "end" if after is None else after))
    return out


def _text(value: str) -> str:
    """Text safe inside a quoted Graphviz label."""
    return value.replace("\\", "\\\\").replace('"', '\\"')


def _label(title: str, role: str, note: str = "", width: int = 26) -> str:
    lines = [_text(line) for line in textwrap.wrap(title or "", width) or [""]]
    label = "\\n".join(lines)
    label += f"\\n\\n{_text(role)}" if role else ""
    return label + (f"\\n({note})" if note else "")


def dot(steps: list, name=lambda text: text or "", direction: str = "LR") -> str:
    """The step tree as Graphviz text. ``name`` translates a title or a role."""
    main, children = step_tree(steps)
    on_main = {s["n"] for s in main}
    failure = {k["n"] for kids in children.values()
               for k, bad in zip(kids, failure_branches(kids), strict=True) if bad}
    lines = [
        "digraph procedure {",
        f'  rankdir={direction}; bgcolor="transparent"; nodesep=0.35; ranksep=0.45;',
        '  node [fontname="Helvetica" fontsize=10]; edge [color="#64748b" arrowsize=0.7];',
        '  start [shape=circle label="" width=0.28 style=filled fillcolor="#dcfce7" '
        'color="#15803d" tooltip="start"];',
        '  end [shape=circle label="" width=0.28 penwidth=3 style=filled fillcolor="#fee2e2" '
        'color="#991b1b" tooltip="end"];',
    ]
    apart = set(unreached(steps))
    for s in sorted(steps, key=lambda s: s["n"]):
        if s["n"] in apart:
            # published, but after a step that always ends the procedure: shown
            # apart, with no flow through it
            lines.append(f'  s{s["n"]} [shape=box style="rounded,dashed" color="#94a3b8" '
                         f'fontcolor="#64748b" '
                         f'label="{_label(name(s["title"]), name(s["role"]), "not reached")}"];')
            lines.append(f'  end -> s{s["n"]} [style=invis];')
            continue
        colour = FAILURE if s["n"] in failure else _TASK if s["n"] in on_main else _BRANCH
        fill = "#fef2f2" if s["n"] in failure else "#eff6ff" if s["n"] in on_main else "#f8fafc"
        note = "unsuccessful" if s["n"] in failure else ""      # in words, not by colour alone
        lines.append(f'  s{s["n"]} [shape=box style="rounded,filled" fillcolor="{fill}" '
                     f'color="{colour}" penwidth={2 if s["n"] in failure else 1} '
                     f'label="{_label(name(s["title"]), name(s["role"]), note)}"];')
    choices = set()
    for a, b in flow(steps):
        src = "start" if a == "start" else f"s{a}"
        dst = "end" if b == "end" else f"s{b}"
        if a != "start" and b != "end" and len(children.get(a, [])) > 1 and b not in on_main:
            if a not in choices:
                choices.add(a)
                lines.append(f'  g{a} [shape=diamond label="X" width=0.4 height=0.4 '
                             'fixedsize=true style=filled fillcolor="#fef9c3" '
                             'color="#a16207" tooltip="one of these"];')
                lines.append(f"  s{a} -> g{a};")
            src = f"g{a}"
        lines.append(f"  {src} -> {dst};")
    return "\n".join(lines + ["}"])


def mitos_bpmn_url(pid: str, digital: bool = False) -> str:
    """Where MITOS shows its own BPMN diagram of procedure ``pid``."""
    return f"https://mitos.gov.gr/bpmn/?pid={pid}&type={'digital' if digital else 'manual'}"
