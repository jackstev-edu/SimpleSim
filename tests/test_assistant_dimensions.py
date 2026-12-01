"""The dimensions to vary, read from the user's reply in code (src/assistant/dimensions.py).

User test P1 answered the dimension question with "Keep the hole diameter fixed" twice and was asked a
third time (user-test/results/P1, log entries 17 to 22). These tests replay his replies. They need the
root requirements only: a scripted fake model stands in for OpenAI.
"""

import pytest

from src.assistant.dimensions import named_dimensions, recorded_note, vary_from_reply
from src.pydiscovery.families import FAMILIES
from tests.test_assistant_api import call, make, post, reply, say, upload  # noqa: F401  make is a fixture

V1 = FAMILIES["l_bracket_gusset_v1"]
LABELS = V1.labels
ASKED = "Which dimensions may the search change? You can say \"all\" or name specific dimensions."
ALL_BUT_HOLE = [c for c in LABELS if c != "hole_diameter_mm"]


@pytest.mark.parametrize("text", [
    "Keep the hole diameter fixed",  # P1, log entries 18 and 20
    "every dimension except hole is ok",  # P1, log entry 22: what he typed in the end
    "Vary all except the hole diameter",  # today's quick reply
    "Don't change the hole",
    "The hole diameter stays at 8 mm",
    "everything but the hole diameter",
])
def test_a_dimension_to_keep_means_the_others_may_change(text):
    assert vary_from_reply(text, LABELS, ASKED) == ALL_BUT_HOLE


def test_several_dimensions_to_keep_and_the_longest_label_wins():
    out = vary_from_reply("Keep the gusset thickness and the hole diameter fixed", LABELS)
    assert out == [c for c in LABELS if c not in ("gusset_thickness_mm", "hole_diameter_mm")]  # not the plain Thickness
    assert named_dimensions("the gusset thickness", LABELS) == ["gusset_thickness_mm"]
    assert named_dimensions("thickness and gusset thickness", LABELS) == ["thickness_mm", "gusset_thickness_mm"]


@pytest.mark.parametrize("text,asked", [
    ("Vary every dimension", ""),
    ("all dimensions can change", ""),
    ("all", ASKED),  # a bare "all" counts only as an answer to the dimension question
    ("Yes, all of them", ASKED),
])
def test_all_means_every_dimension(text, asked):
    assert vary_from_reply(text, LABELS, asked) == list(LABELS)


@pytest.mark.parametrize("text", [
    "Vary only these dimensions: Thickness, Flange length. Keep all other dimensions fixed.",  # the picker: a list to vary
    "Vary all the others",  # relative to an earlier answer
    "keep thickness the same but change the flange length",  # both in one sentence
    "Thickness and flange length",
    "Keep the thickness above 5 mm",  # a limit, not a dimension to hold
    "The flange is bolted to a wall and fixed",  # about the support, not a dimension
    "Keep the load on the arm fixed at 300 N",
    "keep the gusset fixed",  # two dimensions carry that word
    "Keep everything fixed",
    "all",  # no dimension question was asked
    "Yes", "1.5 is fine", "Use aluminum 6061", "Minimize mass",
    "A 300 N load pushes straight down at the tip of the horizontal leg.",
])
def test_anything_else_is_left_to_the_model(text):
    assert vary_from_reply(text, LABELS) is None


def test_look_alike_labels_in_another_family():
    labels = FAMILIES["t09_perforated_gusset_v1"].labels
    assert "hole_diameter_mm" not in vary_from_reply("Keep the hole diameter fixed", labels)
    kept = [c for c in labels if c not in vary_from_reply("keep the rib hole fixed", labels)]
    assert [labels[c] for c in kept] == ["Rib hole diameter"]
    assert vary_from_reply("keep the hole fixed", labels) is None  # "hole" alone fits two dimensions there


def test_the_note_for_the_model_names_what_was_stored():
    note = recorded_note(ALL_BUT_HOLE, LABELS)
    assert note.startswith("[Recorded by the app:") and "Hole diameter stays fixed" in note
    assert "Gusset length" in note and "Do not ask which dimensions may change again" in note


# ---------------------------------------------------------------- P1's conversation, replayed through the assistant


def _api(make, *script):
    return make(reply(say(ASKED)), *script)


def test_p1_reply_is_stored_before_the_model_answers(make, tmp_path):
    api, client = _api(make, reply(say("Understood. What safety factor should I use?")))
    upload(api, tmp_path, name="bracket_B.dsco", family=V1)
    events = list(post(api, "send", {"text": "Keep the hole diameter fixed"})[1])
    assert [e["type"] for e in events] == ["text", "done"]
    front = api.session.front
    assert front.inputs.vary == ALL_BUT_HOLE  # stored by code: the scripted model never called record_study_inputs
    sent = [m for m in client.sent[-1]["input"] if m.get("role") == "user"][-1]  # what the model was shown for this turn
    assert sent["content"].startswith("Keep the hole diameter fixed\n[Recorded by the app:")
    assert "Hole diameter stays fixed" in sent["content"]
    logged = [e for e in front.log.entries if e.get("data", {}).get("vary")]
    assert logged and logged[-1]["data"]["vary"] == ALL_BUT_HOLE


def test_the_search_keeps_the_hole_fixed_although_the_model_never_passed_it_on(make, tmp_path):
    """The end the user test should have reached after one answer: a study with the hole diameter held."""
    api, _ = _api(
        make,
        reply(call("record_study_inputs", {"safety_factor": 1.5, "objective": "mass_kg", "direction": "minimize"}, "a")),
        reply(call("confirm_setup", {}, "b"), call("optimize_design", {}, "c")),
        reply(say("The recommended design is lighter than the baseline.")),
        reply(say("Here is the result.")),
    )
    upload(api, tmp_path, name="bracket_B.dsco", family=V1)
    done = list(post(api, "send", {"text": "Keep the hole diameter fixed"})[1])[-1]
    ranges = {p["name"]: (p["low_mm"], p["high_mm"]) for p in done["run"]["result"]["spec"]["parameters"]}
    assert ranges["hole_diameter_mm"][0] == ranges["hole_diameter_mm"][1] == V1.baseline_mm["hole_diameter_mm"]
    assert all(low < high for name, (low, high) in ranges.items() if name != "hole_diameter_mm")


def test_the_prompt_tells_the_model_not_to_ask_again():
    from src.assistant.front import PROMPT

    p = " ".join(PROMPT.split())
    assert "which dimensions stay fixed, every other dimension may change" in p and "[Recorded by the app" in p
