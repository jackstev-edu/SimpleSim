"""The launcher's model download: only a hash-checked file reaches the GP cache."""

from __future__ import annotations

import importlib.util
import json
import pickle
import types
from pathlib import Path

import pytest

sklearn = pytest.importorskip("sklearn")

from src.models.datasets import FAMILY_DIRS, resolve_source  # noqa: E402
from src.models.gp import trained_gp  # noqa: E402

LOCAL = Path(__file__).resolve().parents[1] / "deploy" / "local"
spec = importlib.util.spec_from_file_location("fetch_models", LOCAL / "fetch_models.py")
fetch_models = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fetch_models)

MANIFEST = json.loads((LOCAL / "models.json").read_text(encoding="utf-8"))
BLOB = pickle.dumps(types.SimpleNamespace(tag="published fit"))  # stands in for the 68 MB pickle


def _manifest(family: str, sha: str | None = None) -> tuple[dict, dict]:
    """The real manifest entry, pointed at the stand-in bytes and this scikit-learn."""
    entry = {**MANIFEST["files"][family], "sha256": sha or fetch_models.sha256(BLOB), "bytes": len(BLOB)}
    return entry, {**MANIFEST, "sklearn": sklearn.__version__}


def _serve(url: str, dest: Path) -> None:
    dest.write_bytes(BLOB)


def test_manifest_covers_every_gp_family_and_matches_the_committed_data():
    assert set(MANIFEST["files"]) == set(FAMILY_DIRS)
    for family, entry in MANIFEST["files"].items():  # a changed dataset must come with a retrained model
        assert fetch_models.table_hash(resolve_source(family)) == entry["data_sha256"]
        assert len(entry["sha256"]) == 64 and len(MANIFEST["revision"]) == 40


@pytest.mark.parametrize("family", list(FAMILY_DIRS))
def test_a_verified_file_lands_where_trained_gp_loads_it(family, tmp_path):
    entry, manifest = _manifest(family)
    seen = []
    status = fetch_models.fetch(family, entry, manifest, fetcher=lambda u, d: (seen.append(u), _serve(u, d)), cache_dir=tmp_path)
    assert "verified" in status
    assert seen == [f"https://huggingface.co/{MANIFEST['repo']}/resolve/{MANIFEST['revision']}/{entry['path']}"]
    assert trained_gp(family, cache_dir=tmp_path).tag == "published fit"  # loaded, not retrained
    assert fetch_models.fetch(family, entry, manifest, fetcher=None, cache_dir=tmp_path) == "already here"


def test_a_file_with_the_wrong_hash_is_dropped(tmp_path):
    entry, manifest = _manifest("l_bracket_v0", sha="0" * 64)
    with pytest.raises(RuntimeError, match="SHA-256"):
        fetch_models.fetch("l_bracket_v0", entry, manifest, fetcher=_serve, cache_dir=tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_a_failed_download_leaves_nothing_behind(tmp_path):
    entry, manifest = _manifest("l_bracket_v0")

    def offline(url, dest):
        dest.write_bytes(BLOB[:10])
        raise OSError("no network")

    with pytest.raises(OSError):
        fetch_models.fetch("l_bracket_v0", entry, manifest, fetcher=offline, cache_dir=tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_another_scikit_learn_version_is_not_given_the_file(tmp_path):
    entry, manifest = _manifest("l_bracket_v0")
    with pytest.raises(RuntimeError, match="scikit-learn"):
        fetch_models.fetch("l_bracket_v0", entry, {**manifest, "sklearn": "0.0"}, fetcher=_serve, cache_dir=tmp_path)
    assert list(tmp_path.iterdir()) == []
