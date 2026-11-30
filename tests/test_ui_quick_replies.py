"""Quick-reply checks: every button offered under the chat box must answer the question just asked.

The quick-reply functions sit between two markers in src/ui/index.html and use no DOM, so Node can run them
as they are. The replay uses the first user test (user-test/results/P1), where the old guesser matched
keywords anywhere in the message and offered answers to other questions. Skips when Node is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "src" / "ui" / "index.html"
P1_LOG = ROOT / "user-test" / "results" / "P1" / "decision_log.jsonl"
START, END = "// quick-replies:start", "// quick-replies:end"

YES_NO = {"Yes", "No"}
SUPPORT = {"Back face fixed to a wall"}
SETUP = {"Yes, the setup is right", "No, something is off"}
# Valid answers to each assistant question in the P1 decision log, by its number in the log.
P1_VALID = {
    1: SUPPORT,  # "Where is the bracket held?"
    3: SUPPORT,  # same question after "Set to aluminum 6061-T6."
    5: SUPPORT,
    7: SUPPORT,
    9: YES_NO,  # "Is the back face against a wall and fixed?"
    11: YES_NO | {"Use 1.5", "Use 2.0"},  # "1.5 is a common choice; would you like to use that?"
    14: {"Minimize mass", "Reduce maximum stress", "Reduce maximum displacement"},  # the three it lists
    17: {"Vary every dimension", "Vary all except the hole diameter"},  # "Which dimensions may the search change?"
    19: YES_NO,  # "Should the search vary all the other dimensions and keep Hole diameter fixed?"
    21: {"Vary all the others", "Vary all except the hole diameter"},  # the hole is already fixed here
    24: SETUP | {"Use ANSYS"},  # the setup card: "Does this setup look right?"
    26: SETUP,  # "Is the full setup card I showed correct?"
}
# What the tester was offered or sent in P1: an answer to an earlier question, not the one on screen.
P1_WRONG = {
    3: "Yes, use aluminum 6061",
    5: "Yes, use aluminum 6061",
    7: "Yes",
    19: "Keep the hole diameter fixed",
    21: "Keep the hole diameter fixed",
    24: "Use 1.5",
}


def quick(*events: dict) -> list[list[str]]:
    """The buttons the page would show for each text event, from the page's own code run in Node."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node is not installed; the quick-reply functions cannot run outside a browser")
    page = PAGE.read_text(encoding="utf-8")
    block = page[page.index(START) : page.index(END)]
    script = block + "\nconst events = JSON.parse(require('fs').readFileSync(0, 'utf8'));\nconsole.log(JSON.stringify(events.map(quickFor)));\n"
    done = subprocess.run([node, "-e", script], input=json.dumps(events), capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def say(text: str) -> list[str]:
    return quick({"type": "text", "text": text})[0]


def p1_questions() -> dict[int, str]:
    rows = [json.loads(line) for line in P1_LOG.read_text(encoding="utf-8").splitlines() if line.strip()]
    return {row["seq"]: row["text"] for row in rows if row["kind"] == "question"}


def test_p1_replay_covers_every_assistant_question():
    # A new question in the log needs its own valid answers here.
    assert sorted(p1_questions()) == sorted(P1_VALID)


def test_every_button_in_the_p1_replay_answers_the_question_asked():
    questions = p1_questions()
    offered = dict(zip(questions, quick(*({"type": "text", "text": text} for text in questions.values()))))
    for seq, buttons in offered.items():
        assert buttons, f"#{seq}: no buttons for {questions[seq]!r}"
        assert set(buttons) <= P1_VALID[seq], f"#{seq}: {buttons} offered for {questions[seq]!r}"
        assert P1_WRONG.get(seq) not in buttons, f"#{seq}: the P1 mistake {P1_WRONG.get(seq)!r} is offered again"


def test_only_the_last_question_sentence_is_matched():
    # The material named in the first sentence must not turn into a material answer.
    assert say("Set to aluminum 6061-T6. Where is the bracket held?") == ["Back face fixed to a wall"]
    # A decimal point does not end a sentence, and the hint after the question is not the question.
    assert say("I see an L-bracket. What safety factor do you want? 1.5 is a common choice.") == ["Use 1.5", "Use 2.0"]
    assert say("Which safety factor, 1.5 or 2.5?") == ["Use 1.5", "Use 2.5"]


def test_objective_choices_are_not_mistaken_for_a_safety_factor_limit():
    question = ("What should the search optimize: lower mass, lower maximum stress, "
                "lower maximum displacement, or higher safety factor?")
    assert say(question) == [
        "Minimize mass", "Reduce maximum stress", "Reduce maximum displacement", "Increase safety factor",
    ]
    assert say("What minimum safety factor should the search use to optimize mass?") == ["Use 1.5", "Use 2.0"]


def test_setup_card_is_checked_before_the_safety_factor():
    assert say("Safety factor: 1.5. Does this setup with the safety factor look right?") == ["Yes, the setup is right", "No, something is off"]
    assert say("Is the setup card right?") == ["Yes, the setup is right", "No, something is off"]


def test_dimension_questions():
    assert say("Which dimensions may the search change?") == ["Vary every dimension", "Vary all except the hole diameter"]
    assert say("Should every dimension be allowed to change?") == ["Yes", "No"]  # a yes/no follow-up
    assert say("Should the search keep the hole diameter fixed?") == ["Yes", "No"]  # "fixed" here is not the support


def test_yes_no_fallback_only_for_yes_no_questions():
    assert say("Shall I start the search?") == ["Yes", "No"]
    assert say("The load is 500 N, right?") == ["Yes", "No"]
    assert say("How large is the load?") == []  # an open question with no known answers
    assert say("And the load?") == []  # not clearly a yes/no question
    assert say("Do you want it lighter or stiffer?") == []  # alternatives, so Yes and No do not fit
    assert say("Done. I set the material.") == []  # a statement


def test_server_options_win_over_the_guess():
    events = [
        {"type": "text", "text": "What safety factor do you want?", "options": ["Use 3.0"]},
        {"type": "text", "text": "Where is the bracket held?", "options": []},  # the server offers none
        {"type": "text", "text": "Where is the bracket held?", "options": ["Back face", 2]},  # not a list of strings
        {"type": "text", "text": "Pick one?", "options": [str(n) for n in range(9)]},
    ]
    assert quick(*events) == [["Use 3.0"], [], ["Back face fixed to a wall"], ["0", "1", "2", "3", "4", "5"]]
