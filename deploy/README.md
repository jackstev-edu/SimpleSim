# deploy

| Folder | What it is |
| --- | --- |
| `local/` | `start.ps1`, the setup script behind `Launch SimpleSim GUI.bat`. The Mac and Linux launcher, `Launch SimpleSim GUI.command`, carries its own copy of the same steps. `fetch_models.py` and `models.json` are the model download both use. See "Start here" in the root README. |
| `hf/` | The Hugging Face dataset card and model card, and `stage.py`, which writes both repos from this checkout. |
| `space/` | An untested recipe for hosting the GUI in a Docker container (written for a Hugging Face Docker Space). The project is submitted as a local app, so nothing is hosted from it. |

## The launcher, step by step

1. Downloads the `uv` installer 0.12.5 from astral.sh into `.simplesim/uv`. `UV_UNMANAGED_INSTALL` keeps it out of the user profile and leaves `PATH` alone.
2. `uv` downloads Python 3.12 into `.simplesim/python`, creates `.simplesim/venv` and installs `requirements-demo.txt` from PyPI, wheels only.
3. `fetch_models.py` downloads the two trained Gaussian processes from the Hugging Face model repo at the revision pinned in `models.json`, checks each file's SHA-256 against the value in `models.json`, and puts it in `data/processed/gp_cache`, where `trained_gp()` looks. A file is skipped when the hash, the data table or the scikit-learn version does not match. Any model still missing is then trained from `data/processed` (10 to 40 minutes), so a failed download slows the setup but does not stop it.
4. Writes `.simplesim/ready`. Later starts skip steps 1 to 3.
5. Reads the chat key from `openai_key.txt`, then runs `launch_gui.py`, which serves the page on 127.0.0.1 and opens the browser.

Before step 1, when `OPENAI_API_KEY` is not set and `openai_key.txt` is missing or empty, the launcher asks for an OpenAI key with hidden input. A pasted key is saved to `openai_key.txt` (gitignored); Enter skips, and the chat stays off. It does not ask when there is no terminal to type in.

A failed step prints what to do and stops. Starting the launcher again continues from the step that failed. Deleting `.simplesim` resets it.

## Publishing the dataset and the models

```bash
python deploy/hf/stage.py --out ../hf_stage
hf upload jackstev/simplesim-bracket-fea ../hf_stage/dataset . --repo-type dataset
hf upload jackstev/simplesim-bracket-surrogates ../hf_stage/model .
```

## The Docker recipe (not tested)

Hugging Face asks for a paid plan to host a Docker Space, so this image was never built or deployed. Treat the commands as a starting point.

```bash
docker build -t simplesim deploy/space
docker run --rm -p 7860:7860 simplesim        # then open http://localhost:7860
```

The image is meant to clone the public repository, install the pinned packages and train the models at build time. Pass `-e OPENAI_API_KEY=...` to `docker run` for the chat.
