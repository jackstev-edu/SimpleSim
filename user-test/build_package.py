"""Build the user-test package for the tester's Mac or Windows PC: a folder outside the repo plus its zip.

    python user-test/build_package.py ../user-test-package     # from the repo root; needs OPENAI_API_KEY set

The app is the committed HEAD (git archive), so commit first. The API key is written only into the package
folder, never into the repo: the script refuses a target inside the repo.
"""

from __future__ import annotations

import io
import os
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
HERE = REPO / "user-test"
SKIP = ("practice/results/", "examples/pyansys/", "user-test/")  # old runs (135 MB), ANSYS-only parts, this folder
TOP = ["start.sh", "collect_results.sh", "start.bat", "collect_results.bat", "requirements-test.txt", "README-tester.docx", "questionnaire.docx", "parts"]


def build(target: Path, key: str) -> Path:
    target = target.resolve()
    if target == REPO or REPO in target.parents:
        raise SystemExit(f"Refusing: {target} is inside the repo, and the package holds the API key.")
    if not key.strip():
        raise SystemExit("Set OPENAI_API_KEY first: the package needs the key.")
    if target.exists():  # an earlier build can leave read-only folders, which Windows refuses to delete
        shutil.rmtree(target, onexc=lambda fn, p, _e: (os.chmod(p, 0o777), fn(p)))
    (target / "app").mkdir(parents=True)
    tar = subprocess.run(["git", "archive", "HEAD"], cwd=REPO, check=True, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        t.extractall(target / "app", members=[m for m in t.getmembers() if not m.name.startswith(SKIP)], filter="data")
    for name in TOP:
        src = HERE / name
        (shutil.copytree if src.is_dir() else shutil.copy2)(src, target / name)
    for sh in target.glob("*.sh"):
        assert b"\r" not in sh.read_bytes(), f"{sh.name} has Windows line endings; bash on the Mac would fail"
    for bat in target.glob("*.bat"):
        assert b"\r\n" in bat.read_bytes(), f"{bat.name} needs Windows line endings; cmd misreads LF-only files"
    (target / "api_key.txt").write_text(key.strip() + "\n", encoding="utf-8")
    zip_path = target.with_suffix(".zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(target.rglob("*")):
            if f.is_file():
                info = zipfile.ZipInfo.from_file(f, Path(target.name) / f.relative_to(target))
                info.external_attr = (0o755 if f.suffix == ".sh" else 0o644) << 16  # Mac keeps the run flag
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, f.read_bytes())
    return zip_path


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    print(f"Package zip: {build(Path(sys.argv[1]), os.environ.get('OPENAI_API_KEY', ''))}")
