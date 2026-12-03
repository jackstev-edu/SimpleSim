# SimpleSim

Course project for 24-679 Designing & Prototyping AI Systems (CMU, Fall 2026). Track: Synopsys (Ansys) **Simulation-Driven Design Optimization**.

SimpleSim is an AI advisor that helps students and early-career engineers decide what to change on a structural bracket after a simulation, and explains why. A student uploads a bracket part, confirms its setup and states a goal in plain language. The agent turns the goal into a study, a surrogate model trained on our own CalculiX runs shortlists designs, an engine checks the finalists, and the UI explains the pick with values to enter in Ansys Discovery. This runs end to end for twelve bracket families.

## Start here: run the app

No Python, no ANSYS, no account and no key are needed.

1. **Download.** On the [GitHub page](https://github.com/jackstev-edu/SimpleSim), click the green **Code** button, then **Download ZIP**.
2. **Unzip.** Windows: right-click the zip file and choose **Extract All**. Mac: double-click the zip file.
3. **Start.** Open the unzipped folder and double-click **Launch SimpleSim GUI**. Windows: the one of type "Windows Batch File". Mac: the one ending in `.command`. It first asks for an OpenAI key: paste yours and press Enter, or just press Enter to skip.
4. **Wait.** The first start takes about 5 minutes and needs the internet. You do not have to do anything else. Then your browser opens SimpleSim by itself. Every later start takes a few seconds.

Then, in the **Agent** window on the right of the page:

1. Click **Use demo L-bracket**.
2. Check the setup card and click **Save and confirm setup**.
3. Click **Part setup**, then **Manual optimization**, then **Optimize**. The first search takes about 15 seconds.
4. Read the answer: **Recommendations** says which dimensions to change and why, **Variations** lists the designs, **Graphs** plots them against the limits.

To stop the app, close the black launcher window.

### What you need

| | |
| --- | --- |
| Computer | Windows 10 or 11, or a Mac. Linux works too. |
| Internet | For the first start only. |
| Disk space | About 1 GB. |
| Time | About 5 minutes the first time, seconds after that. |
| Not needed | Admin rights, Python, ANSYS, any account, any key. |

### Is it safe?

- **It stays in its own folder.** The launcher puts its own copy of Python and its packages in a folder named `.simplesim` inside the SimpleSim folder. It installs nothing anywhere else, changes no system settings and asks for no password.
- **It downloads four things**, all from their official sources and at fixed versions: the `uv` installer 0.12.5 (astral.sh), Python 3.12, the packages listed in [requirements-demo.txt](requirements-demo.txt) (PyPI), and our two trained model files from our [Hugging Face model page](https://huggingface.co/jackstev/simplesim-bracket-surrogates). Each model file is used only if it matches the fingerprint (SHA-256) stored in [deploy/local/models.json](deploy/local/models.json).
- **It runs only on your computer.** The page is served at the address `127.0.0.1`, which other computers cannot reach.
- **Nothing is sent anywhere**, unless you turn on the chat (below). Then your chat messages and the study data go to OpenAI.
- **To remove it, delete the SimpleSim folder.** Nothing else is left behind.
- **You can read what it does.** The launchers are short: [Launch SimpleSim GUI.bat](Launch%20SimpleSim%20GUI.bat) starts [deploy/local/start.ps1](deploy/local/start.ps1) on Windows, and [Launch SimpleSim GUI.command](Launch%20SimpleSim%20GUI.command) is the Mac and Linux one. Both use [deploy/local/fetch_models.py](deploy/local/fetch_models.py) for the model files.

Your computer may warn you because the file came from the internet:

- **Windows:** a blue "Windows protected your PC" box. Click **More info**, then **Run anyway**.
- **Mac:** "cannot be opened because it is from an unidentified developer". Open the **Terminal** app, type `sh` and a space, drag the launcher file into the Terminal window, and press Return.

### Optional: turn on the chat

The chat assistant uses OpenAI and needs a key. Without one, the page says the chat is off and everything above still works. When the launcher starts and has no key, it asks "Paste an OpenAI key to turn on the chat, or press Enter to skip:"; paste the key and press Enter (it is never shown on screen), or press Enter to go on with the chat off. A pasted key is saved in `openai_key.txt` inside the SimpleSim folder, which git ignores, so the launcher asks only until a key is saved, and deleting that file removes the key. The app stops the chat at $0.20 per start (`SIMPLESIM_SESSION_BUDGET_USD` changes the cap). It uses `gpt-6-luna` and writes its cost to `practice/spend.csv`.

### If the launcher fails

Check the internet connection and start it again; it continues where it stopped. If only the model files cannot be downloaded, the launcher says so and trains the models on your computer instead, which takes 10 to 40 minutes. If it still fails, install [Python 3.12](https://www.python.org/downloads/) and run the three commands under "For developers" below.

## Links

| What | Where |
| --- | --- |
| Model card | https://huggingface.co/jackstev/simplesim-bracket-surrogates |
| Dataset | https://huggingface.co/datasets/jackstev/simplesim-bracket-fea |
| Colab notebook | https://colab.research.google.com/github/jackstev-edu/SimpleSim/blob/main/notebooks/simplesim_surrogates.ipynb |
| Submission summary | [SUBMISSION.md](SUBMISSION.md) |
| Rubric self-check | [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md) |

## For developers

Python 3.12. `requirements-demo.txt` is the pinned set for the GUI, the models, the notebook and the tests. `requirements.txt` keeps the minimum versions the four roles share and is what CI installs.

```bash
git clone https://github.com/jackstev-edu/SimpleSim.git
cd SimpleSim
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-demo.txt
python -m pytest tests -q          # about 30 s to 4 min; tests for optional installs skip
python launch_gui.py               # the same app, in your own environment
```

`python launch_gui.py --engine ansys` and the other engines need your own environment with the optional packages below; the double-click launchers use their own environment, which has only the packages in `requirements-demo.txt`. With only Python and no packages, `python launch_gui.py` still opens the page and replays three stored studies. The chat reads `OPENAI_API_KEY` from the environment. Never put a key in code or in a tracked file.

Other parts to open: `examples/l_bracket.scdocx`, the STEP files in `data/processed/formal_multifamily_v1/baseline_step/` (the page asks which bracket it is), and `user-test/parts/`. Bad input gets a plain message, not a crash: try a load of 5000 N, a safety-factor limit of 50, or a `.txt` file.

More detail: [src/ui/README.md](src/ui/README.md) for the page, [docs/pydiscovery.md](docs/pydiscovery.md) for the emulator behind it, [docs/assistant-api.md](docs/assistant-api.md) for the chat routes.

## Train and evaluate the models

The surrogates are a power law and a Gaussian process on a power-law mean, trained on the CalculiX datasets in `data/processed/`. Protocol, results and limits are in [docs/models.md](docs/models.md) and on the model card.

```bash
python -m src.models.benchmark --family l_bracket_v0 --no-autogluon                 # a few minutes
python -m src.models.benchmark --family l_bracket_gusset_v1 --no-autogluon --no-curve --restarts 1   # 15 to 20 minutes
python -m src.models.multifamily --benchmark        # the ten templates; add --gp for the slow comparison row
python -m src.models.multifamily --fit              # rewrite src/models/template_fits.json
```

Each benchmark prints its table and writes `docs/model_data/<family>_benchmark.json`. The GP retrains from the family's `model_dataset.csv` when the app first needs it and caches the fit under `data/processed/gp_cache/`. The double-click launcher fills that cache with the published fits instead, so it does not train. The [notebook](notebooks/simplesim_surrogates.ipynb) runs the same code from the Hugging Face copy of the data and ends with a prediction. `python deploy/hf/stage.py --out <folder>` stages the dataset and model repos for upload.

## Known limits

- **Twelve bracket families only:** the L-bracket v0, the gusseted v1 and the templates T01 to T10. Any other part is handed to the ANSYS agent, which needs a local ANSYS 2026 R1.
- **The default check is not independent.** Finalists are checked by the fitted power-law engine, which comes from the same CalculiX runs the shortlist model learned from, and the result says so. A CalculiX or ANSYS check needs local installs and, through the GUI, covers v0 and v1 only.
- **Look-alike parts need a marker or an answer.** T02 and T03, and the gusseted v1 and T08, share parameter names. A `family_code` in the part file settles it; otherwise the user is asked. A STEP file carries no parameters, so it always asks which bracket it is.
- **The demo parts are synthetic.** They copy the layout of a real Discovery file but were not saved by Discovery, and nobody has checked that Discovery rebuilds a part whose stored values were edited.
- **The assistant can still take a wrong turn.** In the latest template benchmark, one of 30 runs handed a known bracket to the ANSYS path (`practice/fast/README.md`).
- **One user test so far** (`user-test/results/P1`).

## Team agreement (read this first)

Four people build four layers at the same time. The layers connect only through the four contract files in [`contracts/`](contracts/README.md):

| Hand-off | File | Owner pair |
| --- | --- | --- |
| Agent to Model | `study_spec.json` | Yunus, Jack |
| Data to Model | `runs.csv` | Can, Jack |
| Model to Agent | `prediction.json` | Jack, Yunus |
| Agent to UI | `result.json` | Yunus, Arin |

Each contract has a Pydantic model, a passing example and a fake stand-in, so nobody waits on anyone. Changing a contract needs approval from both owners. `python -m pytest tests -q` runs on every push and fails when a hand-off breaks.

## Repo map

```
contracts/      shared models, fakes, examples (the team agreement)
src/
  data/         Role 1: CadQuery, Gmsh and CalculiX pipeline that generated the datasets
  models/       Role 2: power-law and GP predictors, benchmarks
  pydiscovery/  PyDiscovery emulator and the GUI's two APIs
  agent/        Role 3: ANSYS design agent (tool loop, prompt)
  assistant/    Role 3: request to spec, explanation with number check, verdict, decision log
  eval/         Role 3: practice-set runner support (simulated user, grader)
  sim/          SpaceClaim geometry edits and Mechanical solves (PyAnsys)
  ui/           Role 4: the interface (index.html) and its fixtures
data/processed/ the three committed datasets (also on Hugging Face)
notebooks/      the Colab notebook
deploy/         the launcher's setup script, dataset card, model card, staging script, optional Docker recipe
scripts/        runnable checks, e.g. smoke_loop.py
practice/       practice problems, answer keys, graded results, spend ledger
user-test/      the unmoderated user-test package and its results
examples/       sample parts
tests/          contract, model, API and UI tests
docs/           design notes, model notes and the GenAI use log
```

## Optional: CalculiX and ANSYS

The solver pipeline, the `src/sim` tools, the ANSYS agent, the practice set and `app.py` need their own packages, and the ANSYS parts need a local ANSYS 2026 R1 (Mechanical and SpaceClaim; the Student version works). Without them their tests skip.

```bash
pip install -r src/data/requirements.txt    # CadQuery, Gmsh, CalculiX: regenerate data, the calculix engine
pip install -r src/sim/requirements.txt     # PyAnsys, Gradio: the ANSYS agent and app.py
python -m scripts.smoke_loop                # geometry edit, solve, plausibility checks
python -m scripts.smoke_tools               # the agent's tools, scripted, no LLM cost
python app.py                               # dev chat app on http://127.0.0.1:7860, needs OPENAI_API_KEY
```

Student licence note: SpaceClaim can only save `.scdocx` and `.pmdb` (STEP, IGES and Parasolid export is blocked), but STEP import works.

## Team

Arin Rothschild, Jin Can, Yunus Polatoglu, Jack Stevens.

## License and GenAI use

Code is MIT ([LICENSE](LICENSE)); the datasets under `data/processed/` are CC BY 4.0. We log how we use GenAI tools in [docs/genai-log.md](docs/genai-log.md), as the course requires.
