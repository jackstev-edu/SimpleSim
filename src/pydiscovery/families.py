"""Bracket shapes the emulator can rebuild, and how file parameter names map to contract names.

A real Discovery backend can resize any part. The emulator only knows families that Role 1's
solver can regenerate, so a part is solvable here only when its parameters match a family.
Twelve families: the v0 L-bracket, the v1 gusseted bracket (three more dimensions and named
geometry rules from Role 1's spec, so a design that cannot be built is refused by name) and
Role 1's ten templates T01 to T10 (src/models/template_families.py carries their tables,
rules and volumes; the fitted engine carries one power law each).

Parameter names alone cannot tell every family apart. Two pairs share one parameter set: the
single-slot T02 with the twin-slot T03, and the gusseted v1 with the twin-gusset T08. match_family
never picks between tied families on its own. A file settles the tie with a constant parameter
named family_code whose value is the family's number in FAMILY_CODES (Discovery parameters are
numeric, and the reader reports lengths in mm, so T03 is family_code = 3 mm). A caller can also
name the family. With neither, the result is flagged ambiguous and lists every candidate, so the
caller asks the user or runs each candidate. family_code is a marker, not a dimension: it never
enters a name mapping, a design or a StudySpec.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Callable

from contracts.models import FAMILY_PARAMS, PARAM_NAMES
from src.models import template_families as templates


@dataclass(frozen=True)
class Family:
    key: str  # StudySpec.bracket_family
    title: str
    labels: dict[str, str]  # contract name -> name used in Discovery files and on screen
    ranges_mm: dict[str, tuple[float, float]]  # where Role 1 has solved designs
    baseline_mm: dict[str, float]
    force_range_n: tuple[float, float]
    load_direction: tuple[float, float, float]  # the only direction the family models
    fixed_face: str
    load_face: str
    rules: Callable[[dict[str, float]], list[str]] = field(default=lambda design: [])  # geometry rules a design must pass

    def contract_name(self, name: str) -> str | None:
        """Contract name for a file or contract parameter name, ignoring case, spaces and units."""
        key = _norm(name)
        for contract, label in self.labels.items():
            if key in (_norm(contract), _norm(label)):
                return contract
        return None

    def failed_rules(self, design_mm: dict[str, float]) -> list[str]:
        """Why this design cannot be built, or an empty list."""
        return self.rules(design_mm)

    def valid(self, design_mm: dict[str, float]) -> bool:
        return not self.rules(design_mm)


# Role 1's v0 family, from docs/bracket_family_v0.md.
L_BRACKET_V0 = Family(
    key="l_bracket_v0",
    title="L-bracket v0",
    labels={
        "thickness_mm": "Thickness",
        "flange_length_mm": "Flange length",
        "arm_width_mm": "Arm width",
        "hole_diameter_mm": "Hole diameter",
        "fillet_radius_mm": "Fillet radius",
    },
    ranges_mm={
        "thickness_mm": (4.0, 10.0),
        "flange_length_mm": (75.0, 120.0),
        "arm_width_mm": (32.0, 60.0),
        "hole_diameter_mm": (6.0, 12.0),
        "fillet_radius_mm": (2.0, 8.0),
    },
    baseline_mm={
        "thickness_mm": 6.0,
        "flange_length_mm": 80.0,
        "arm_width_mm": 40.0,
        "hole_diameter_mm": 8.0,
        "fillet_radius_mm": 4.0,
    },
    force_range_n=(100.0, 1000.0),
    load_direction=(0.0, -1.0, 0.0),
    fixed_face="back face at X = 0",
    load_face="free-end face at max X",
)


def _gusset_rules(design_mm: dict[str, float]) -> list[str]:
    """Role 1's named v1 geometry rules (src/data/gusset_v1/spec.py), which import nothing beyond pydantic."""
    from src.data.gusset_v1.spec import failed_rules

    return failed_rules(_Geometry(design_mm))


class _Geometry:
    """Attribute access over a design dict, the shape the rules read."""

    def __init__(self, design_mm: dict[str, float]):
        self.__dict__.update(design_mm)


# Role 1's v1 family, from docs/bracket_family_v1_l_bracket_gusset_v1.md and the dataset's summary.json.
L_BRACKET_GUSSET_V1 = Family(
    key="l_bracket_gusset_v1",
    title="Gusseted L-bracket v1",
    labels={
        **L_BRACKET_V0.labels,
        "vertical_height_mm": "Vertical height",
        "gusset_thickness_mm": "Gusset thickness",
        "gusset_length_mm": "Gusset length",
    },
    ranges_mm={
        **L_BRACKET_V0.ranges_mm,
        "fillet_radius_mm": (2.5, 8.0),  # kept apart from the 2 mm junction fillet
        "vertical_height_mm": (50.0, 90.0),
        "gusset_thickness_mm": (3.0, 10.0),
        "gusset_length_mm": (12.0, 35.0),
    },
    baseline_mm={
        **L_BRACKET_V0.baseline_mm,
        "vertical_height_mm": 60.0,
        "gusset_thickness_mm": 6.0,
        "gusset_length_mm": 20.0,
    },
    force_range_n=(100.0, 1000.0),
    load_direction=(0.0, -1.0, 0.0),
    fixed_face="back face at X = 0",
    load_face="free-end face at max X",
    rules=_gusset_rules,
)

def _template_family(key: str) -> Family:
    """One of Role 1's templates, from the tables in src/models/template_families.py."""
    title, _, _ = templates.TEMPLATES[key]
    names = templates.template_params(key)
    return Family(
        key=key,
        title=title,
        labels={n: templates.LABELS[n] for n in names},
        ranges_mm=templates.template_ranges(key),
        baseline_mm=templates.template_baseline(key),
        force_range_n=(100.0, 1000.0),
        load_direction=(0.0, -1.0, 0.0),
        fixed_face="back face at X = 0",
        load_face="free-end face at max X",
        rules=lambda design, key=key: templates.failed_rules(key, design),
    )


TEMPLATE_FAMILIES = {key: _template_family(key) for key in templates.TEMPLATES}
FAMILIES = {L_BRACKET_V0.key: L_BRACKET_V0, L_BRACKET_GUSSET_V1.key: L_BRACKET_GUSSET_V1, **TEMPLATE_FAMILIES}
for _family in FAMILIES.values():  # stays in step with the contracts
    assert tuple(_family.labels) == FAMILY_PARAMS[_family.key], _family.key
assert set(L_BRACKET_V0.labels) == set(PARAM_NAMES)
assert set(FAMILIES) == set(FAMILY_PARAMS), "every contract family has an emulator family"


FAMILY_CODE = "family_code"  # the marker parameter a part file carries to name its family
FAMILY_CODES: dict[str, int] = {  # a template's code is its T number; the two L-brackets sit apart at 100
    "l_bracket_v0": 100,
    "l_bracket_gusset_v1": 101,
    "t01_double_hole_v1": 1,
    "t02_single_slot_v1": 2,
    "t03_twin_slot_v1": 3,
    "t04_rounded_window_v1": 4,
    "t05_side_notches_v1": 5,
    "t06_tapered_v1": 6,
    "t07_stepped_v1": 7,
    "t08_twin_gusset_v1": 8,
    "t09_perforated_gusset_v1": 9,
    "t10_offset_planform_v1": 10,
}
_BY_CODE = {code: key for key, code in FAMILY_CODES.items()}
assert set(FAMILY_CODES) == set(FAMILIES) and len(_BY_CODE) == len(FAMILIES), "one unique code per family"


class FamilyMismatch(ValueError):
    """The file's family_code, or the family the caller named, contradicts the file's parameter names."""


@dataclass(frozen=True)
class FamilyMatch:
    """What match_family found: one family with its mapping, or the tied candidates and why none was chosen."""

    family: Family | None = None  # the chosen family; None when nothing fits or a tie is open
    mapping: dict[str, str] = field(default_factory=dict)  # file name -> contract name, never family_code
    candidates: tuple[Family, ...] = ()  # every family tied at the largest size, chosen one included
    ambiguous: bool = False  # True: several candidates and no signal picked one
    reason: str = ""  # how the family was chosen, or why none was
    decided_by: str = ""  # "names", "family_code" or "override"; empty when no family was chosen


def is_family_code(name: str) -> bool:
    """True for the marker parameter, however the file spells it ('family_code', 'Family code')."""
    return _norm(name) == _norm(FAMILY_CODE)


def family_titles(families: Iterable[Family]) -> str:
    """'Single-slot bracket T02 or Twin-slot bracket T03', for questions and messages."""
    titles = [f.title for f in families]
    return " or ".join([", ".join(titles[:-1]), titles[-1]] if len(titles) > 1 else titles)


def match_family(parameters: Iterable[str] | Mapping[str, float], family: str | Family | None = None) -> FamilyMatch:
    """The family whose every parameter appears in the file, with file name -> contract name.

    parameters: the file's parameter names, or name -> value so a family_code in the file can be read
    (a bare list of names carries no values, so a marker in it is skipped).
    family: the caller's own answer. It wins over the marker, as long as the file's parameters fit it.
    Raises FamilyMismatch when the marker or the named family contradicts the parameter names.
    """
    names = list(parameters)
    values = parameters if isinstance(parameters, Mapping) else {}
    markers = [n for n in names if is_family_code(n)]  # kept out of every mapping below
    full: dict[str, dict[str, str]] = {}  # family key -> mapping, for each family named in full
    for fam in FAMILIES.values():
        mapping = {}
        for name in names:
            contract = None if name in markers else fam.contract_name(name)
            if contract:
                mapping[name] = contract
        if set(mapping.values()) == set(fam.labels):
            full[fam.key] = mapping
    size = max((len(FAMILIES[key].labels) for key in full), default=0)  # a gusset file also names the five v0 dimensions
    tied = tuple(FAMILIES[key] for key in full if len(FAMILIES[key].labels) == size)
    fits = f"its parameters fit the {family_titles(tied)}" if tied else "its parameters fit no known bracket"

    def chosen(fam: Family, by: str, reason: str) -> FamilyMatch:
        return FamilyMatch(fam, full[fam.key], tied, False, reason, by)

    if family is not None:  # the caller's answer outranks the file's marker
        key = family.key if isinstance(family, Family) else family
        if key not in FAMILIES:
            raise ValueError(f"Unknown bracket {key!r}. Known: {sorted(FAMILIES)}.")
        if key not in full or FAMILIES[key] not in tied:  # a smaller family would drop named dimensions
            raise FamilyMismatch(f"This file can't be read as the {FAMILIES[key].title}: {fits}.")
        return chosen(FAMILIES[key], "override", f"The caller said this is the {FAMILIES[key].title}.")
    code = _file_code(markers, values)
    if code is not None:
        coded = FAMILIES[_BY_CODE[code]]
        if coded not in tied:  # the marker and the names disagree: refuse, never guess
            raise FamilyMismatch(f"The file's {FAMILY_CODE} is {code}, the {coded.title}, but {fits}. Correct the file or name the family.")
        return chosen(coded, "family_code", f"The file's {FAMILY_CODE} {code} marks it as the {coded.title}.")
    if not tied:
        return FamilyMatch(reason="No known bracket has all of its parameters in this file.")
    if len(tied) == 1:
        return chosen(tied[0], "names", f"Only the {tied[0].title} has all of its parameters in this file.")
    return FamilyMatch(candidates=tied, ambiguous=True,
                       reason=f"The file's parameters fit the {family_titles(tied)} equally and it has no {FAMILY_CODE} to say which.")


def _file_code(markers: list[str], values: Mapping[str, float]) -> int | None:
    """The family code a file carries, or None when it has no marker with a value."""
    if not markers or not values:
        return None
    if len(markers) > 1:
        raise FamilyMismatch(f"The file has {len(markers)} {FAMILY_CODE} parameters ({', '.join(markers)}); it needs one.")
    value = float(values[markers[0]])
    code = round(value)
    if abs(value - code) > 1e-6 or code not in _BY_CODE:  # a typo must not fall back to guessing
        known = ", ".join(f"{c} {FAMILIES[k].title}" for c, k in sorted(_BY_CODE.items()))
        raise FamilyMismatch(f"The file's {FAMILY_CODE} is {value:g}, which is no family's code. Known codes: {known}.")
    return code


def _norm(name: str) -> str:
    """'Flange Length (mm)', 'flange_length_mm' and 'Flange length' all become 'flangelength'."""
    name = re.sub(r"\(.*?\)|\[.*?\]", "", name.lower())
    name = re.sub(r"_mm$|\bmm\b", "", name.strip())
    return re.sub(r"[^a-z]", "", name)


assert not any(f.contract_name(FAMILY_CODE) for f in FAMILIES.values()), "family_code is a marker, never a dimension"
