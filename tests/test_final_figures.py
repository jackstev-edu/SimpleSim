"""The slide figures (scripts/final_figures.py) read their numbers from files in the repo.

The data checks need nothing extra; the drawing check skips without matplotlib.
"""

import struct

import pytest

from scripts import final_figures


def test_dataset_rows_cover_every_family_once():
    rows = dict(final_figures.dataset_rows())
    assert rows["L-bracket (v0)"] == 200 and rows["Gusseted L-bracket (v1)"] == 2048
    templates = {label: n for label, n in rows.items() if label.startswith("T")}
    assert len(templates) == 10 and set(templates.values()) == {80}
    assert sorted(templates)[0] == "T01 double hole" and sorted(templates)[-1] == "T10 offset planform"
    assert sum(rows.values()) == 3048  # the v0 runs repeated in the multi-family table are counted once


def test_v1_errors_are_the_benchmark_medians():
    errors, n_test = final_figures.v1_errors()
    assert n_test == 410
    assert set(errors) == {"max_stress_mpa", "max_disp_mm"}
    for by_model in errors.values():
        assert list(by_model) == ["power_law", "gp", "autogluon"]
    # docs/models.md quotes the same numbers.
    assert round(errors["max_stress_mpa"]["gp"], 2) == 1.87 and round(errors["max_stress_mpa"]["power_law"], 2) == 3.48
    assert round(errors["max_disp_mm"]["autogluon"], 2) == 2.75


def test_figures_are_written_at_slide_size(tmp_path):
    pytest.importorskip("matplotlib")
    paths = final_figures.main(tmp_path)
    assert [p.name for p in paths] == ["dataset_overview.png", "model_comparison_v1.png"]
    for path in paths:
        head = path.read_bytes()[:24]
        assert head[:8] == b"\x89PNG\r\n\x1a\n"
        assert struct.unpack(">II", head[16:24]) == (1920, 1080)  # 16:9
