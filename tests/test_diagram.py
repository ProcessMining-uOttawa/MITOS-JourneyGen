"""A procedure drawn as a diagram shows the flow the generator follows."""
import os
import random

import diagram
import generate as g

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT = g.Catalogue(os.path.join(ROOT, "catalogue.json.gz"),
                  os.path.join(ROOT, "translations_en.json"))


def step(n, title, parent=None, exit=False):
    return {"n": n, "title": title, "role": "Clerk", "how": None, "min": "PT1M", "max": "PT5M",
            "parent": parent, "exit": exit}


def test_a_procedure_without_alternatives_is_a_line():
    flow = diagram.flow([step(1, "Receive"), step(2, "Check"), step(3, "Issue")])
    assert flow == [("start", 1), (1, 2), (2, 3), (3, "end")]
    dot = diagram.dot([step(1, "Receive"), step(2, "Check"), step(3, "Issue")])
    assert dot.startswith("digraph") and "diamond" not in dot       # no gateway
    assert dot.count("->") == 4 and "Receive" in dot and "Clerk" in dot


def test_alternatives_leave_through_a_gateway_and_rejoin_the_main_line():
    # After step 2 either 3 (then on to 5) or 4, a refusal that ends the procedure.
    steps = [step(1, "Receive"), step(2, "Check"), step(3, "Approval", parent=2),
             step(4, "Απόρριψη αίτησης", parent=2, exit=True), step(5, "Issue")]
    assert diagram.flow(steps) == [("start", 1), (1, 2), (2, 3), (2, 4), (3, 5), (4, "end"),
                                   (5, "end")]
    dot = diagram.dot(steps)
    assert dot.count("diamond") == 1                 # one exclusive gateway, after step 2
    assert "s2 -> g2" in dot and "g2 -> s3" in dot and "g2 -> s4" in dot
    assert "s2 -> s3" not in dot
    # the alternative the generator counts as a failure is marked as one
    failure = next(line for line in dot.splitlines() if line.strip().startswith("s4 "))
    assert diagram.FAILURE in failure
    assert all(diagram.FAILURE not in line for line in dot.splitlines()
               if line.strip().startswith(("s1 ", "s2 ", "s3 ", "s5 ")))


def test_a_single_alternative_is_no_choice():
    steps = [step(1, "Receive"), step(2, "Sign", parent=1), step(3, "Issue")]
    assert diagram.flow(steps) == [("start", 1), (1, 2), (2, 3), (3, "end")]
    assert "diamond" not in diagram.dot(steps)


def test_labels_are_translated_and_cannot_break_the_drawing():
    steps = [step(1, 'Say "yes" \\ or <no>')]
    dot = diagram.dot(steps, name=str.upper)
    assert 'SAY \\"YES\\"' in dot and "CLERK" in dot
    assert dot.count("{") == dot.count("}") == 1
    assert diagram.dot([]) .count("->") == 1          # nothing published: start to end


def test_every_path_the_generator_walks_is_a_path_of_the_diagram():
    rng = random.Random(3)
    checked = 0
    for pid, proc in sorted(CAT.procedures.items()):
        for steps in (proc["steps"], proc["digital_steps"]):
            if not steps or rng.random() > 0.15:
                continue
            edges = set(diagram.flow(steps))
            for _ in range(8):
                path, _negative = g.walk(steps, rng, 1.0)
                numbers = ["start"] + [s["n"] for s in path] + ["end"]
                for a, b in zip(numbers, numbers[1:], strict=False):
                    assert (a, b) in edges, (pid, a, b)
                checked += 1
    assert checked > 2000


def test_steps_after_an_unconditional_end_are_not_part_of_the_flow():
    # Step 2 ends the procedure whatever happens; MITOS still lists a step 3.
    steps = [step(1, "Receive"), step(2, "Issue", exit=True), step(3, "Archive")]
    assert diagram.flow(steps) == [("start", 1), (1, 2), (2, "end")]
    assert diagram.unreached(steps) == [3]
    dot = diagram.dot(steps)
    node = next(line for line in dot.splitlines() if line.strip().startswith("s3 "))
    assert "dashed" in node and "not reached" in node
    assert "s3 -> " not in dot and "-> s3;" not in dot           # no flow through it
    assert diagram.unreached([step(1, "Receive"), step(2, "Issue")]) == []


def test_in_the_real_catalogue_every_step_of_the_flow_can_be_reached():
    for pid in ("104872", "144400", "955481"):
        for steps in (CAT.procedures[pid]["steps"], CAT.procedures[pid]["digital_steps"]):
            edges = diagram.flow(steps)
            reached = {"start"}
            for _ in range(len(steps) + 1):
                reached |= {b for a, b in edges if a in reached}
            assert {a for a, _ in edges} <= reached, pid
            numbers = {s["n"] for s in steps}
            assert reached - {"start", "end"} == numbers - set(diagram.unreached(steps)), pid
    assert diagram.unreached(CAT.procedures["104872"]["steps"])    # the case that was found


def test_a_failure_branch_says_so_in_words():
    steps = [step(1, "Check"), step(2, "Approval", parent=1),
             step(3, "Απόρριψη αίτησης", parent=1, exit=True)]
    dot = diagram.dot(steps)
    failure = next(line for line in dot.splitlines() if line.strip().startswith("s3 "))
    assert "unsuccessful" in failure
    assert "unsuccessful" not in next(line for line in dot.splitlines()
                                      if line.strip().startswith("s2 "))
