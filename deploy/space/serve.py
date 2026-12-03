"""Serve the SimpleSim GUI on a public host and port for the Hugging Face Space.

    python deploy/space/serve.py        # binds 0.0.0.0:7860, or HOST and PORT from the environment

Same server as launch_gui.py (static page, PyDiscovery API, assistant API), without the browser.
Without OPENAI_API_KEY the chat reports that it is off and the manual optimization still works.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)  # dataset and cache paths are relative to the repo root

from launch_gui import build_server, load_api, load_assistant  # noqa: E402


def main() -> None:
    host, port = os.environ.get("HOST", "0.0.0.0"), int(os.environ.get("PORT", "7860"))
    api = load_api("fitted", os.environ.get("SIMPLESIM_PREDICTOR", "auto"))
    assistant = load_assistant("fitted")
    server = build_server(api, host=host, port=port, assistant=assistant, shared_setup=True)
    print(f"SimpleSim GUI serving on {host}:{port}", flush=True)
    if api is not None:
        print(f"PyDiscovery engine: {api.engine}. Predictor {api.predictor_note}.", flush=True)
    if assistant is not None:
        print(f"Assistant: {assistant.status()['message']}", flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()
        if assistant is not None:
            assistant.shutdown()


if __name__ == "__main__":
    main()
