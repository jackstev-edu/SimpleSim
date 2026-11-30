"""Families that share one parameter set (T02 with T03, the gusseted v1 with T08) are never guessed.

match_family returns a FamilyMatch: one family, or the tied candidates flagged ambiguous. A family_code
parameter in the file or the caller's own answer settles a tie; a marker that contradicts the names is
an error. An open tie reaches the user as a question (interactive) or as one labelled result per
candidate (unattended), and family_code never enters a mapping, a design or a StudySpec.
Every test writes its own part files and needs nothing beyond numpy.
"""

import pytest

from contracts.models import FAMILY_PARAMS, Result, StudySpec
from src.pydiscovery import (FAMILIES, FAMILY_CODES, App, FamilyMatch, FamilyMismatch, FamilyResult, PyDiscoveryTools, SetupError,
                             match_family, open_part, save_with_parameters)
from src.pydiscovery.demo import main as demo_main
from src.pydiscovery.demo_part import write_demo_part
from src.pydiscovery.families import FAMILY_CODE, is_family_code

T02, T03, V1, T08 = "t02_single_slot_v1", "t03_twin_slot_v1", "l_bracket_gusset_v1", "t08_twin_gusset_v1"
TIES = {T02: T03, T03: T02, V1: T08, T08: V1}  # each tied family and its look-alike
LIMITS = [("safety_factor", ">=", 1.5), ("max_disp_mm", "<=", 0.5)]


def demo_parameters(key: str, code: float | None = None) -> dict[str, float]:
    """A file's parameters for one family at its baseline: label -> mm, plus the marker when a code is given."""
    fam = FAMILIES[key]
    params = {fam.labels[c]: v for c, v in fam.baseline_mm.items()}
    return params if code is None else {**params, FAMILY_CODE: float(code)}


def part_file(tmp_path, key: str, marker: bool = True, name: str | None = None, **kwargs):
    return write_demo_part(tmp_path / (name or f"{key}.dsco"), family=FAMILIES[key], family_code=marker, **kwargs)


# ---------------------------------------------------------------- match_family


def test_codes_cover_every_family_once():
    assert set(FAMILY_CODES) == set(FAMILIES) == set(FAMILY_PARAMS) and len(FAMILY_CODES) == 12
    assert len(set(FAMILY_CODES.values())) == 12 and all(isinstance(c, int) and c > 0 for c in FAMILY_CODES.values())
    assert [FAMILY_CODES[k] for k in FAMILIES if k.startswith("t")] == list(range(1, 11))  # a template's code is its T number
    assert is_family_code("family_code") and is_family_code("Family code") and not is_family_code("Fillet radius")
    assert all(f.contract_name(FAMILY_CODE) is None for f in FAMILIES.values())  # never a dimension of any family


@pytest.mark.parametrize("key", list(FAMILIES))
def test_every_family_round_trips_with_and_without_the_marker(key):
    fam = FAMILIES[key]
    marked = match_family(demo_parameters(key, FAMILY_CODES[key]))
    assert isinstance(marked, FamilyMatch) and marked.family is fam and not marked.ambiguous and marked.decided_by == "family_code"
    assert set(marked.mapping.values()) == set(FAMILY_PARAMS[key]) and FAMILY_CODE not in marked.mapping
    bare = match_family(demo_parameters(key))
    if key in TIES:  # the names alone can't decide, so nothing is chosen
        assert bare.family is None and bare.ambiguous and bare.mapping == {} and bare.decided_by == ""
        assert {c.key for c in bare.candidates} == {key, TIES[key]} and fam.title in bare.reason and FAMILIES[TIES[key]].title in bare.reason
    else:
        assert bare.family is fam and not bare.ambiguous and bare.decided_by == "names" and bare.candidates == (fam,)
        assert set(bare.mapping.values()) == set(FAMILY_PARAMS[key])
    assert match_family(list(demo_parameters(key))).ambiguous == (key in TIES)  # a bare list of names behaves the same


@pytest.mark.parametrize("key", list(TIES))
def test_marker_or_override_settles_a_tie(key):
    fam, other = FAMILIES[key], FAMILIES[TIES[key]]
    marked = match_family(demo_parameters(key, FAMILY_CODES[key]))
    assert marked.family is fam and {c.key for c in marked.candidates} == {fam.key, other.key}  # the tie it settled stays visible
    named = match_family(demo_parameters(key), family=key)
    assert named.family is fam and named.decided_by == "override" and not named.ambiguous
    assert match_family(list(demo_parameters(key)), family=fam).family is fam  # a Family object works as the override too
    wins = match_family(demo_parameters(key, FAMILY_CODES[TIES[key]]), family=key)  # the caller outranks the file's marker
    assert wins.family is fam and wins.decided_by == "override"


@pytest.mark.parametrize("key", list(TIES))
def test_a_wrong_marker_is_an_error_not_a_guess(key):
    with pytest.raises(FamilyMismatch, match="family_code is 5"):  # T05's code on a slot or gusset file
        match_family(demo_parameters(key, 5))
    with pytest.raises(FamilyMismatch, match="no family's code"):
        match_family(demo_parameters(key, 42))
    with pytest.raises(FamilyMismatch, match="no family's code"):
        match_family(demo_parameters(key, FAMILY_CODES[key] + 0.5))  # a code is a whole number


def test_marker_and_override_must_fit_the_names():
    with pytest.raises(FamilyMismatch, match="fit no known bracket"):
        match_family({"Thickness": 6.0, FAMILY_CODE: 3.0})  # says T03 but names almost nothing
    with pytest.raises(FamilyMismatch, match="family_code is 3"):
        match_family(demo_parameters("l_bracket_v0", 3))  # one candidate, and the marker names another family
    with pytest.raises(FamilyMismatch, match="can't be read as the L-bracket v0"):
        match_family(demo_parameters(V1), family="l_bracket_v0")  # a smaller family would drop three named dimensions
    with pytest.raises(FamilyMismatch, match="can't be read as the Twin-slot"):
        match_family(demo_parameters("t06_tapered_v1"), family=T03)
    with pytest.raises(ValueError, match="Unknown bracket"):
        match_family(demo_parameters(T02), family="t99_made_up")
    with pytest.raises(FamilyMismatch, match="needs one"):
        match_family({**demo_parameters(T03, 3), "Family code": 3.0})  # two markers in one file


def test_two_different_families_named_in_full_are_a_tie_too():
    both = {**demo_parameters("t06_tapered_v1"), "Step trim": 4.5}  # every T06 name and every T07 name
    found = match_family(both)
    assert found.ambiguous and {c.key for c in found.candidates} == {"t06_tapered_v1", "t07_stepped_v1"}


# ---------------------------------------------------------------- part files


@pytest.mark.parametrize("key", list(FAMILIES))
def test_demo_parts_carry_the_marker_and_open_as_their_family(tmp_path, key):
    """The benchmark's own call (src/eval/fast_runner.py): no physics, default marker. Yunus's family check reads spec.bracket_family."""
    part = App().open(write_demo_part(tmp_path / f"{key}.dsco", family=FAMILIES[key], physics=False))
    assert part.family is FAMILIES[key] and part.candidates == () and part.state()["family"] == key
    assert set(part.values_mm) == set(FAMILY_PARAMS[key]) == set(part.file_names) and part.values_mm == FAMILIES[key].baseline_mm
    marker = [p for p in part.setup.parameters if is_family_code(p.name)]
    assert len(marker) == 1 and marker[0].value == FAMILY_CODES[key]  # read back in mm, like any length
    text = part.setup.setup_text()
    assert f"Family code: {FAMILY_CODES[key]}" in text and FAMILY_CODE not in text.split("Can change:")[1].splitlines()[0]


@pytest.mark.parametrize("key", [k for k in FAMILIES if k not in TIES])
def test_unmarked_parts_of_the_other_families_still_open(tmp_path, key):
    part = App().open(part_file(tmp_path, key, marker=False))
    assert part.family is FAMILIES[key] and part.missing == [] and part.family_source == "names"


@pytest.mark.parametrize("key", list(TIES))
def test_unmarked_tied_part_asks_which_bracket(tmp_path, key):
    from src.assistant.path_rule import part_path

    fam, other = FAMILIES[key], FAMILIES[TIES[key]]
    part = App().open(part_file(tmp_path, key, marker=False))
    assert part.family is None and {c.key for c in part.candidates} == {key, TIES[key]} and part.values_mm == {}
    assert part.problems == [] and len(part.missing) == 1  # a question for the user, not a blocker
    assert fam.title in part.missing[0] and other.title in part.missing[0] and "(use_family)" in part.missing[0]
    assert "Bracket: not certain" in part.describe() and fam.title in part.describe() and other.title in part.describe()
    state = part.state()
    assert state["family"] is None and state["family_ambiguous"] and {c["key"] for c in state["family_candidates"]} == {key, TIES[key]}
    assert part_path(part) is None  # Role 3's path rule: ask the user, don't hand a known bracket to ANSYS
    for refused in (part.confirm, part.solve, part.optimize):
        with pytest.raises(SetupError):
            refused()
    part.use_family(key)  # the user's answer
    assert part.family is fam and part.candidates == () and part.also_fits == (other,) and part.family_source == "override"
    assert part.values_mm == fam.baseline_mm and part.missing == [] and not part.confirmed


def test_agent_tools_ask_then_take_the_users_answer(tmp_path):
    tools = PyDiscoveryTools()
    opened = tools.call("open_part", {"path": str(part_file(tmp_path, T03, marker=False))})
    assert opened["ok"] and opened["state"]["family"] is None and opened["state"]["family_ambiguous"]
    assert "Single-slot bracket T02 or Twin-slot bracket T03" in opened["message"]  # the card names both for the agent to ask
    refused = tools.call("confirm_setup")
    assert not refused["ok"] and "Twin-slot bracket T03" in refused["message"]
    assert not tools.call("optimize_design", {"constraints": [{"metric": "safety_factor", "op": ">=", "value": 1.5}]})["ok"]
    wrong = tools.call("use_family", {"family": "t06_tapered_v1"})
    assert not wrong["ok"] and "can't be read as the Tapered bracket T06" in wrong["message"]
    picked = tools.call("use_family", {"family": T03})
    assert picked["ok"] and picked["state"]["family"] == T03 and "Twin-slot bracket T03, as the user said" in picked["message"]
    assert tools.call("confirm_setup")["ok"]
    out = tools.call("optimize_design", {"constraints": [{"metric": "safety_factor", "op": ">=", "value": 1.5}]})
    spec = StudySpec.model_validate(out["study_spec"])
    assert spec.bracket_family == T03 and any("the user said so" in a and "Single-slot bracket T02" in a for a in spec.assumptions)


def test_marked_tied_parts_optimize_their_own_family(tmp_path):
    for key in TIES:
        part = App().open(part_file(tmp_path, key))
        assert part.family is FAMILIES[key] and part.family_source == "family_code" and part.missing == []
        part.confirm()
        result = part.optimize(constraints=LIMITS, n_candidates=600, n_verify=2)
        assert result.spec.bracket_family == key and part.last_prediction.model_name.endswith(key.replace("l_bracket_gusset_v1", "v1"))
        assert any("family_code says so" in a for a in result.spec.assumptions) and not any("not certain" in w for w in result.warnings)


def test_file_whose_marker_contradicts_its_names_does_not_open(tmp_path):
    good = part_file(tmp_path, T03)
    bad = save_with_parameters(good, tmp_path / "mislabelled.dsco", {FAMILY_CODE: 5.0})  # T05's code on a slot part
    with pytest.raises(FamilyMismatch, match="family_code is 5, the Side-notch bracket T05"):
        App().open(bad)
    out = PyDiscoveryTools().call("open_part", {"path": str(bad)})
    assert not out["ok"] and "family_code is 5" in out["message"]
    part = App().open(bad, family=T03)  # the caller's answer outranks the bad marker
    assert part.family is FAMILIES[T03] and part.family_source == "override"
    swapped = save_with_parameters(good, tmp_path / "t02_marked.dsco", {FAMILY_CODE: 2.0})  # a valid code for the look-alike
    assert App().open(swapped).family is FAMILIES[T02]  # the marker is the file's word; nothing in the names can contradict it


# ---------------------------------------------------------------- family_code is never a dimension


def test_family_code_never_reaches_a_mapping_a_design_or_a_spec(tmp_path):
    for key in (T03, T08, "l_bracket_v0"):
        fam = FAMILIES[key]
        part = App().open(part_file(tmp_path, key))
        assert FAMILY_CODE not in part.values_mm and FAMILY_CODE not in part.file_names and FAMILY_CODE not in part.file_names.values()
        assert all(d["contract_name"] != FAMILY_CODE and not is_family_code(d["name"]) for d in part.state()["dimensions"])
        with pytest.raises(ValueError, match="Unknown dimension"):
            part.set_dimensions({FAMILY_CODE: 4.0})  # not something a user or agent can change
        part.confirm()
        with pytest.raises(ValueError, match="Unknown dimension"):
            part.optimize(vary=[FAMILY_CODE])
        result = part.optimize(constraints=LIMITS, n_candidates=600, n_verify=2)
        spec = StudySpec.model_validate(result.spec.model_dump())  # _unique_params: exactly the family's keys
        assert [p.name for p in spec.parameters] == list(FAMILY_PARAMS[key])
        Result.model_validate(result.model_dump())
        designs = [result.baseline.design] + [f.design for f in result.finalists] + [c.design for c in part.last_prediction.shortlist]
        assert all(set(d) == set(FAMILY_PARAMS[key]) for d in designs)
        if result.recommended:
            saved = part.save(tmp_path / f"{key}_opt.dsco", result.recommended.design)
            again = App().open(saved)  # the copy keeps its marker, so it reopens as the same family
            assert again.family is fam and again.values_mm == pytest.approx(result.recommended.design)
            assert [p.value for p in open_part(saved).parameters if is_family_code(p.name)] == [FAMILY_CODES[key]]


# ---------------------------------------------------------------- the unattended path


def test_unattended_tie_returns_every_candidate_labelled(tmp_path):
    part = App().open(part_file(tmp_path, T03, marker=False))
    with pytest.raises(SetupError, match="Confirm the setup"):
        part.optimize_candidates(constraints=LIMITS)  # the physics still needs a confirmation
    part.confirm(ambiguous_ok=True)
    with pytest.raises(SetupError, match="optimize_candidates"):
        part.optimize(constraints=LIMITS)  # one result would look certain
    with pytest.raises(SetupError, match="Single-slot bracket T02 or Twin-slot bracket T03"):
        part.solve()
    runs = part.optimize_candidates(constraints=LIMITS, n_candidates=600, n_verify=2)
    assert [r.family.key for r in runs] == [T02, T03] and all(isinstance(r, FamilyResult) and r.ambiguous for r in runs)
    for run, other in zip(runs, (FAMILIES[T03], FAMILIES[T02])):
        assert run.result.spec.bracket_family == run.family.key and run.prediction.model_name == f"power_law_{run.family.key}"
        assert run.result.warnings[0].startswith("Bracket not certain") and run.family.title in run.result.warnings[0] and other.title in run.result.warnings[0]
        assert any("not confirmed, one of several readings" in a for a in run.result.spec.assumptions)
        assert all(set(f.design) == set(FAMILY_PARAMS[run.family.key]) for f in run.result.finalists)
    assert runs[0].result.baseline.mass_kg > runs[1].result.baseline.mass_kg  # two slots remove more metal than one
    assert part.last_result is None and part.family is None and part.last_candidates == runs  # still no single answer


def test_unattended_tie_reports_a_candidate_the_file_does_not_suit(tmp_path):
    part = App().open(part_file(tmp_path, V1, marker=False))  # v1's 6 mm gusset is outside T08's 3 to 5 mm
    part.confirm(ambiguous_ok=True)
    by_key = {r.family.key: r for r in part.optimize_candidates(constraints=LIMITS, n_candidates=600, n_verify=2)}
    assert set(by_key) == {V1, T08} and all(r.ambiguous for r in by_key.values())
    assert by_key[V1].result.spec.bracket_family == V1 and by_key[V1].problems == ()
    assert by_key[T08].result is None and any("Gusset thickness is 6 mm, outside 3 to 5 mm" in p for p in by_key[T08].problems)
    assert part.family is None  # one reading failing does not make the other one certain


def test_unattended_path_on_a_known_family_is_one_certain_result(tmp_path):
    part = App().open(part_file(tmp_path, T03))
    with pytest.raises(SetupError, match="Confirm the setup"):
        part.optimize_candidates()  # not confirmed yet
    part.confirm(ambiguous_ok=True)  # harmless when there is no tie
    runs = part.optimize_candidates(constraints=LIMITS, n_candidates=600, n_verify=2)
    assert len(runs) == 1 and runs[0].family is FAMILIES[T03] and not runs[0].ambiguous and runs[0].result is part.last_result
    assert not any("not certain" in w for w in runs[0].result.warnings)


def test_ambiguous_ok_skips_only_the_family_question(tmp_path):
    part = App().open(part_file(tmp_path, T03, marker=False, physics=False))  # no supports, load or material either
    with pytest.raises(SetupError, match="supports"):
        part.confirm(ambiguous_ok=True)
    with pytest.raises(SetupError, match="use_family"):
        part.set_support()  # the faces belong to a bracket, so the tie comes first
    part.use_family(T03)
    part.set_support()
    part.set_load(500.0)
    part.set_material("structural_steel")
    part.confirm()
    assert part.optimize(constraints=LIMITS, n_candidates=600, n_verify=2).spec.bracket_family == T03


def test_demo_runs_every_candidate_or_takes_the_family_flag(tmp_path, capsys, monkeypatch):
    tied = part_file(tmp_path, T03, marker=False)
    assert demo_main(["--part", str(tied), "--yes", "--out", str(tmp_path / "both")]) == 0
    said = capsys.readouterr().out
    assert "If this is the Single-slot bracket T02" in said and "If this is the Twin-slot bracket T03" in said and "No single answer" in said
    for key in (T02, T03):
        result = Result.model_validate_json((tmp_path / "both" / key / "result.json").read_text(encoding="utf-8"))
        assert result.spec.bracket_family == key and result.warnings[0].startswith("Bracket not certain")
    assert not (tmp_path / "both" / "result.json").exists() and not list((tmp_path / "both").glob("*.dsco"))  # nothing saved as the answer
    assert demo_main(["--part", str(tied), "--family", T03, "--yes", "--out", str(tmp_path / "one")]) == 0
    result = Result.model_validate_json((tmp_path / "one" / "result.json").read_text(encoding="utf-8"))
    assert result.spec.bracket_family == T03 and "Reading it as the Twin-slot bracket T03" in capsys.readouterr().out

    def no_terminal(prompt=""):
        raise EOFError

    monkeypatch.setattr("builtins.input", no_terminal)
    assert demo_main(["--part", str(tied), "--out", str(tmp_path / "none")]) == 0  # the question goes unanswered
    assert "nothing was solved" in capsys.readouterr().out and not (tmp_path / "none").exists()
    answers = iter(["2", "y"])  # the user picks the twin slot, then confirms the card
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))
    assert demo_main(["--part", str(tied), "--out", str(tmp_path / "asked")]) == 0
    result = Result.model_validate_json((tmp_path / "asked" / "result.json").read_text(encoding="utf-8"))
    assert result.spec.bracket_family == T03 and "Which bracket" not in capsys.readouterr().err
