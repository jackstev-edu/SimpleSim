"""family_code N must name Role 1's template TN: the same name, and the same solid as its baseline STEP file.

The real template parts are the ten STEP files in data/processed/formal_multifamily_v1/baseline_step. STEP
carries the shape only, so a template STEP cannot carry the marker: it opens with the bracket question.
"""
from pathlib import Path

import numpy as np
import pytest

from src.models import template_families as tf
from src.pydiscovery import FAMILIES, FAMILY_CODES, App

STEPS = Path(__file__).resolve().parents[1] / "data" / "processed" / "formal_multifamily_v1" / "baseline_step"
TEMPLATES = sorted(tf.TEMPLATES)  # t01_double_hole_v1 ... t10_offset_planform_v1
LOOK_ALIKE = {"t02_single_slot_v1": "t03_twin_slot_v1", "t03_twin_slot_v1": "t02_single_slot_v1"}  # same parameter names


def step_file(key: str) -> Path:
    return STEPS / f"T{FAMILY_CODES[key]:02d}_baseline.step"  # the file Role 1 published under that T number


def model_volume_mm3(key: str) -> float:
    base = tf.template_baseline(key)
    return float(tf.template_volume_mm3(key, np.array([[base[p] for p in tf.template_params(key)]]))[0])


def test_every_template_code_has_its_baseline_step_file():
    assert sorted(p.name for p in STEPS.glob("*.step")) == [f"T{n:02d}_baseline.step" for n in range(1, 11)]
    assert sorted(FAMILY_CODES[k] for k in TEMPLATES) == list(range(1, 11))
    assert all(step_file(k).exists() for k in TEMPLATES)


def test_codes_carry_role1_template_names():
    pytest.importorskip("scipy")  # Role 1's first template module needs it
    from src.data.multifamily_v1 import additional_templates, templates

    role1 = {**templates.NAMES, **additional_templates.NAMES}  # "T03" -> "twin_slot"
    assert sorted(role1) == [f"T{n:02d}" for n in range(1, 11)]
    for key in TEMPLATES:
        number = FAMILY_CODES[key]
        assert key == f"t{number:02d}_{role1[f'T{number:02d}']}_v1"  # code 3 is Role 1's T03, the twin slot
        assert FAMILIES[key].title.endswith(f"T{number:02d}")  # the name the user sees carries the same number


@pytest.mark.parametrize("key", TEMPLATES)
def test_baseline_step_is_the_solid_its_code_names(key):
    cq = pytest.importorskip("cadquery")
    volume = cq.importers.importStep(str(step_file(key))).val().Volume()
    assert volume == pytest.approx(model_volume_mm3(key), rel=5e-4)  # the family's own volume at its baseline
    if key in LOOK_ALIKE:  # the pair names cannot tell apart is told apart by the solid
        assert abs(volume - model_volume_mm3(LOOK_ALIKE[key])) > 0.01 * volume


@pytest.mark.parametrize("key", ["t02_single_slot_v1", "t03_twin_slot_v1", "t08_twin_gusset_v1"])
def test_a_template_step_has_no_marker_and_asks_which_bracket(key):
    part = App().open(step_file(key))
    assert part.setup.file_type == "step" and not part.setup.parameters  # nothing a family_code could sit in
    assert part.family is None and not part.candidates  # not a tie between two: the family is simply unknown
    assert any("(use_family)" in m for m in part.missing)
    part.use_family(key)  # the user's answer settles it, at the family's baseline
    assert part.family is FAMILIES[key] and part.family_source == "baseline"
    assert part.values_mm == dict(FAMILIES[key].baseline_mm)
