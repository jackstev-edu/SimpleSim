# user-test: package for an unmoderated user test on a Mac or Windows PC (no ANSYS)

The tester gets a zip with the app, these files and the API key. The key is **never** in this folder or the repo.

| File | For |
| --- | --- |
| `README-tester.docx` | Tester: setup, the two tasks, sending results back |
| `questionnaire.docx` | Tester: background, task times, 8 ratings, 6 short answers |
| `parts/bracket_A.dsco`, `parts/bracket_B.dsco` | Test parts: L-bracket v0 and gusseted L-bracket v1 (`write_demo_part`, no physics) |
| `start.sh` | Tester (`bash start.sh`): installs uv 0.12.5, Python 3.12 and `requirements-test.txt` on the first run and trains the v0 and v1 GPs into `data/processed/gp_cache` (a v1 GP takes minutes; untrained, the first gusset search stalls a task), then starts `launch_gui.py` with a $1.00 cap |
| `start.bat` | Windows tester (double-click): the same steps as `start.sh`, with uv's PowerShell installer |
| `collect_results.bat` | Windows tester: the same as `collect_results.sh` |
| `collect_results.sh` | Tester: zips `app/outputs`, the ledger and the questionnaire into `send-back.zip` |
| `ANALYSIS-GUIDE.md` | Analysis: what comes back, dry-run reference numbers, known issues |
| `build_package.py` | Us: builds the package outside the repo |

Build (from the repo root, after committing, with `OPENAI_API_KEY` set):

    python user-test/build_package.py ../user-test-package

It writes `../user-test-package/` and `../user-test-package.zip`. The app inside is `git archive HEAD` without `practice/results`, `examples/pyansys` and this folder.
