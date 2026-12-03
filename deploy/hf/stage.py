"""Stage the Hugging Face dataset and model repos from this checkout.

    python deploy/hf/stage.py --out ../hf_stage            # writes ../hf_stage/dataset and ../hf_stage/model
    hf upload <user>/simplesim-bracket-fea ../hf_stage/dataset . --repo-type dataset
    hf upload <user>/simplesim-bracket-surrogates ../hf_stage/model .

Dataset: the three committed folders under data/processed, byte for byte from git (so Role 1's
package_sha256.json still verifies), plus the seeded train, calibration and test rows of the v0
and v1 tables as CSV files, cut by the same split_indices(seed 0) the benchmark uses.
Model: the power-law constants as JSON, the benchmark records and figures behind the card, and
the cached GP pickles when data/processed/gp_cache has them (train them with trained_gp first).
Nothing is uploaded here; the cards are deploy/hf/dataset_card.md and deploy/hf/model_card.md.
"""

from __future__ import annotations

import argparse
import io
import json
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

DATA_FOLDERS = ("formal_v0", "formal_v1_l_bracket_gusset_v1", "formal_multifamily_v1")
HERE = Path(__file__).resolve().parent


def git_bytes(paths: list[str], dest: Path) -> None:
    """Extract committed blobs without line-ending conversion, so hashes match the repository."""
    raw = subprocess.run(["git", "-c", "core.autocrlf=false", "archive", "HEAD", *paths], cwd=ROOT, check=True, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
        tar.extractall(dest, filter="data")


def stage_dataset(out: Path) -> None:
    import pandas as pd

    from src.models.datasets import FAMILY_DIRS, split_indices

    tmp = out / "_git"
    git_bytes([f"data/processed/{d}" for d in DATA_FOLDERS], tmp)
    for d in DATA_FOLDERS:
        shutil.move(str(tmp / "data" / "processed" / d), str(out / d))
    shutil.rmtree(tmp)
    for family, folder in FAMILY_DIRS.items():  # the benchmark's split, written out so the Hub viewer shows it
        frame = pd.read_csv(out / folder.name / "model_dataset.csv")
        parts = dict(zip(("train", "calibration", "test"), split_indices(len(frame), seed=0)))
        splits = out / folder.name / "splits"
        splits.mkdir()
        for name, rows in parts.items():
            frame.iloc[rows].to_csv(splits / f"{name}.csv", index=False, lineterminator="\n")
        print(f"{family}: " + ", ".join(f"{k} {len(v)}" for k, v in parts.items()))
    shutil.copy(HERE / "dataset_card.md", out / "README.md")


def stage_model(out: Path) -> None:
    from src.models.datasets import FAMILY_DIRS
    from src.models.power_law import builtin_fit
    from src.models.template_families import FITS_PATH

    (out / "power_law").mkdir(parents=True)
    for family in FAMILY_DIRS:  # the constants built into power_law.py, as data
        c = builtin_fit(family).constants()
        c = {**c, "family": family, "inputs": list(c["inputs"]), "coef": {m: list(v) for m, v in c["coef"].items()},
             "ranges": {k: list(v) for k, v in c["ranges"].items()}}
        (out / "power_law" / f"{family}.json").write_text(json.dumps(c, indent=1) + "\n", encoding="utf-8")
    shutil.copy(ROOT / FITS_PATH, out / "power_law" / "template_fits.json")
    (out / "evaluation").mkdir()
    for f in sorted((ROOT / "docs" / "model_data").glob("*")):
        shutil.copy(f, out / "evaluation" / f.name)
    (out / "figures").mkdir()
    for name in ("learning_curve_v0.png", "learning_curve_v1.png", "model_comparison_v1.png"):
        shutil.copy(ROOT / "docs" / "figures" / name, out / "figures" / name)
    cache = ROOT / "data" / "processed" / "gp_cache"
    (out / "gp").mkdir()
    for family in FAMILY_DIRS:  # newest cached fit per family, if any was trained in this checkout
        fits = sorted(cache.glob(f"{family}_*.pkl"), key=lambda p: p.stat().st_mtime)
        if fits:
            shutil.copy(fits[-1], out / "gp" / f"gp_{family}.pkl")
            print(f"gp pickle for {family}: {fits[-1].name}")
        else:
            print(f"no cached GP for {family}: run trained_gp('{family}') first to include it")
    shutil.copy(HERE / "model_card.md", out / "README.md")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True, help="empty folder to write dataset/ and model/ into")
    args = ap.parse_args(argv)
    for name, stage in (("dataset", stage_dataset), ("model", stage_model)):
        dest = args.out / name
        if dest.exists():
            raise SystemExit(f"{dest} already exists; choose an empty folder")
        dest.mkdir(parents=True)
        stage(dest)
        print(f"staged {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
