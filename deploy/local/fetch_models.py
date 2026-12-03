"""Fetch the trained GP models for the launcher, so the first start does not train them.

    python deploy/local/fetch_models.py      # run by the launchers from the SimpleSim folder

For each family in models.json: download the published pickle from the Hugging Face model repo at
a pinned revision, check its SHA-256 against the value committed here, and put it where
trained_gp() looks for its cached fit. A file is used only when the hash matches, the data table
is the one the model was trained on and scikit-learn is the pinned version. Anything else is
skipped with a one-line reason, and the launcher's next step trains that model locally instead.
Always exits 0: a failed download must not stop the setup.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
MANIFEST = Path(__file__).with_name("models.json")
TIMEOUT_S = 60


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def table_hash(path: Path) -> str:
    """Hash of a data table with line endings normalized, so a CRLF checkout matches."""
    return sha256(path.read_bytes().replace(b"\r\n", b"\n"))


def download(url: str, dest: Path) -> None:
    """Save url to dest with Python, or with the system's curl when Python cannot verify TLS."""
    try:
        import ssl

        try:
            import truststore  # the operating system's certificate store

            context = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        except ImportError:
            context = ssl.create_default_context()
        with urllib.request.urlopen(url, timeout=TIMEOUT_S, context=context) as response:
            dest.write_bytes(response.read())
    except Exception:  # noqa: BLE001  curl ships with Windows 10, macOS and most Linux
        subprocess.run(["curl", "-LsSf", "--max-time", "600", "-o", str(dest), url], check=True, timeout=660)


def fetch(family: str, entry: dict, manifest: dict, fetcher=download, cache_dir: str | Path | None = None) -> str:
    """Place one family's model in the GP cache. Returns a short status line; raises on failure."""
    import sklearn

    from src.models.datasets import resolve_source
    from src.models.gp import CACHE_DIR, cache_file

    if sklearn.__version__ != manifest["sklearn"]:
        raise RuntimeError(f"scikit-learn is {sklearn.__version__}, the model needs {manifest['sklearn']}")
    target = cache_file(family, cache_dir=cache_dir or CACHE_DIR)
    if target is None:
        raise RuntimeError("its data table is missing")
    if target.exists():
        return "already here"
    if table_hash(resolve_source(family)) != entry["data_sha256"]:
        raise RuntimeError("the data table differs from the one the model was trained on")
    url = f"https://huggingface.co/{manifest['repo']}/resolve/{manifest['revision']}/{entry['path']}"
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_suffix(".part")
    try:
        fetcher(url, part)
        if sha256(part.read_bytes()) != entry["sha256"]:
            raise RuntimeError("the downloaded file failed its SHA-256 check")
        os.replace(part, target)  # only a verified file gets the name trained_gp loads
    finally:
        part.unlink(missing_ok=True)
    return f"downloaded and verified ({entry['bytes'] / 1e6:.1f} MB)"


def main() -> int:
    os.chdir(ROOT)  # the cache and data paths are relative to the repo root
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for family, entry in manifest["files"].items():
        try:
            print(f"  {family}: {fetch(family, entry, manifest)}", flush=True)
        except Exception as exc:  # noqa: BLE001  the launcher trains whatever is missing
            print(f"  {family}: not downloaded ({exc}); it will be trained here instead, which takes 10 to 40 minutes", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
