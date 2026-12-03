# Submission checklist

Self-score against the Functional Prototype Package rubric, with the evidence behind each score. Checked on 2026-12-03 at commit `f0b221d` of `main`. The paste-ready block is [SUBMISSION.md](SUBMISSION.md).

## Scores

| Criterion | Self-score | Why |
| --- | --- | --- |
| Interface | Proficient, Excellent if the local app is approved | The task runs end to end and bad input is handled, but the GUI is a local app, not a hosted one. |
| Models | Excellent | Two model types we trained, a public card with held-out results, error analysis and limits. |
| Data | Excellent | Public on Hugging Face with a card, a working viewer and published splits. |
| Infrastructure | Excellent | Public source, pinned packages, one-step setup, no credentials, every link answers. |

## Interface

- **Runs from a download.** GitHub's own ZIP of `main`, unzipped into a folder with spaces and brackets in its name, started by `Launch SimpleSim GUI.bat` on Windows 11: first start 95 s, second start 5 s. The Mac and Linux launcher, run in a clean Ubuntu 24.04 container as a normal user: first start 45 s, second start 2 s.
- **Stays in its folder.** After setup the only new files are in `.simplesim` (about 490 MB) and `data/processed/gp_cache` (66 MB). Nothing was written to the user profile and `PATH` was unchanged.
- **Representative task.** Use demo L-bracket, confirm, Manual optimization, Optimize: 0.251 kg at safety factor 1.42 (fails the 1.5 limit) becomes 0.231 kg at 1.57. Checked through the API and by clicking through the page in headless Chromium with no page errors. The gusseted bracket and a STEP template were also searched.
- **Chat with a real key.** Four turns (goal, which dimensions, confirm, result) gave the same 0.231 kg design for $0.002. Without a key the page says the chat is off and manual optimization still works.
- **Error handling.** Each of these gets a plain sentence, not a crash: a 5000 N or negative load, a limit no design can meet, a `.txt` file, an STL, a corrupt `.dsco`, an empty upload, an unknown tool, malformed JSON, a missing key, a rejected key, a key with no credit. A failed model download falls back to training.
- **Key prompt.** With no key, both launchers ask "Paste an OpenAI key to turn on the chat, or press Enter to skip:". Tested on Windows and in a Linux container: a pasted key is saved to the gitignored `openai_key.txt` and never shown or logged, Enter skips with the chat off, and a saved or environment key is not asked for again.
- **Gaps.** Not hosted: Hugging Face asked for a paid plan for a Docker Space. Not run on a real Mac. The chat needs an OpenAI key that is not in the repo; the grader pastes one at the prompt.

## Models

- **Card:** https://huggingface.co/jackstev/simplesim-bracket-surrogates, identical to `deploy/hf/model_card.md`. Sections: the models, training, evaluation, error analysis, intended use, limits, use, license.
- **Trained by us.** A Gaussian process on a power-law mean for two bracket families and power laws for ten templates, all fitted to our own CalculiX runs.
- **Held-out evaluation.** Seeded split, 20% test. Gusseted v1, 410 test rows: GP median error 1.87% on stress and 0.02% on deflection, against 39.03% and 55.54% for a median baseline. The whole T07 family is held out of the template table.
- **Numbers come from running the code.** Every table on the card was re-run on 2026-12-03 with the pinned packages (`python -m src.models.benchmark`, `python -m src.models.multifamily --benchmark`). All matched the committed values except one comparison row, which was corrected in `docs/models.md`.
- **Published files work.** The power-law JSON and both GP pickles were downloaded and gave the same predictions as the code. The launcher uses those pickles after a SHA-256 check.
- **Off-the-shelf part.** The chat model, OpenAI `gpt-6-luna`, is described on the card as a component, not as our model.

## Data

- **Dataset:** https://huggingface.co/datasets/jackstev/simplesim-bracket-fea, identical to `deploy/hf/dataset_card.md`. 3,048 distinct solves in three configs.
- **Inspectable.** The Hub viewer shows train, validation and test for each of the three configs.
- **Card covers** source and generation (synthetic, our CadQuery, Gmsh and CalculiX pipeline), preparation and checks, the splits and how they are cut, license (CC BY 4.0), intended use and coverage limits.
- **Same data as the repo.** The notebook asserts that the Hub tables equal the committed tables and that the Hub split files equal the benchmark's seeded split.
- **Note.** `formal_v1_l_bracket_gusset_v1/failure_attempts.csv` records local Windows paths that include a user name. It was already public on GitHub and is published unchanged.

## Infrastructure

- **Source:** https://github.com/jackstev-edu/SimpleSim, public, MIT license in `LICENSE`.
- **Pinned packages:** `requirements-demo.txt`, installed from wheels only. `requirements.txt` (shared minimum versions) is unchanged.
- **Setup steps:** "Start here" in the README for the launcher, "For developers" for a clone. A fresh clone with the pinned packages passes the tests.
- **Tests:** 657 passed, 72 skipped (optional ANSYS and CalculiX installs) on the working tree. GitHub's `contracts` workflow passes on `main`.
- **No credentials.** No key in any tracked file or in git history. `.env`, `openai_key.txt` and `.simplesim/` are gitignored. The key is read from the environment or from `openai_key.txt` and is never printed or logged.
- **Notebook:** `notebooks/simplesim_surrogates.ipynb`, committed with outputs, ran top to bottom in 116 s from an empty folder (it clones the repo and loads the data from Hugging Face). Run locally, not on Colab's servers.
- **Links.** All five links in `SUBMISSION.md` returned 200 without a login, and so did the raw notebook, the ZIP download and the pinned model files.

## Only Jack can do

1. **Get the instructor's approval** for a local application, then replace `TODO(Jack): confirm instructor approval` in `SUBMISSION.md`. In the drafted email, change "about 15 minutes" to "about 5 minutes".
2. **Open the Colab link and choose Runtime, Run all** once. It was executed locally in a clean environment but not on Colab itself.
3. **Ask a teammate with a Mac** to double-click `Launch SimpleSim GUI.command`. It was tested on Linux, not on macOS.
4. **Make sure graders have the OpenAI key.** The launcher asks them to paste it on first start. Do not commit a key.
5. **Tell the team** that the two root launchers now set up their own environment (use `python launch_gui.py --engine ansys` in your own environment for ANSYS or CalculiX) and that the README was reorganized. The team agreement section is unchanged.
6. **Paste `SUBMISSION.md` into Canvas** before Friday, December 4, 11:59 pm ET.

## Not done

- `deploy/space/` (the Docker recipe for a hosted Space) was never built or deployed. It is marked untested in `deploy/README.md`.
- No physical validation and one user test so far, as the README's known limits say.
