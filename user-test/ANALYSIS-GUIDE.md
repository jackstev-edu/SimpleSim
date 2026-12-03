# User test P1: guide for the analysis

Prepared by Yunus on 2026-11-28; the analysis is Arin's.

## Second tester (P2): what changed since P1

Package rebuilt on 2026-12-03 from `main` 3ea8ba0. Same two tasks, facts and questionnaire. **Do not compare P1 and P2 one to one:**

- **The setup card now comes first** (PR #22). The tester opens the part, fills in Support, Load and Material on the card and confirms it before the chat opens. So in Task 2 the assistant only asks about the safety factor, the dimensions to vary and a final confirmation. Support, load and material are no longer chat questions, and the card offers only "Aluminum 6061", so there is no alloy question. P1's results on "asks for what was missing" are therefore not comparable.
- **The quick replies now fit the question** (PRs #16 and #19). P1's "asked 4 times" problem should be gone.
- **Task 1's result is now saved.** P1's reported 0.066 kg was DV1 of the example table that the app shows at start. The tester doc now says to ignore that table.
- The tester may use **Windows** (`start.bat`, `collect_results.bat`).
- Setup now trains the two prediction models (10 to 20 minutes in total). Before this, the first Task 2 search took about 6 minutes.
- Dry run 2026-12-03 (Windows, clean env): Task 1 gave 0.2307 kg at SF 1.57. Task 2 gave 20 % lighter at SF 1.71, with the same design as below.

## The test

- One tester, **P1**: an engineer with little ANSYS experience, on a Mac with nothing installed.
- **Unmoderated.** He runs it alone: no observer, no think-aloud. His questionnaire and the app's logs are the only evidence.
- The team GUI (`launch_gui.py`) runs with the fitted engine, no ANSYS, and `gpt-6-luna`, with a $1.00 cap per app start.
- Two tasks of about 6 minutes each, plus about 6 minutes for the questionnaire:
  - **Task 1:** `bracket_A.dsco` (L-bracket v0), a complete request: steel, 500 N down at the free end, SF 1.5, minimum mass. It tests whether a clear request goes through smoothly.
  - **Task 2:** `bracket_B.dsco` (gusseted L-bracket v1), a vague start ("This is too heavy, make it lighter."). He answers from a facts card: wall at the back, 300 N down at the tip, aluminium. **The safety factor is deliberately missing**, so he has to decide when the assistant asks. This tests the follow-up questions.
- Tester-facing files: `README-tester.docx`, `questionnaire.docx`, `parts/`.

## What comes back (`send-back.zip`)

| File | What it is |
| --- | --- |
| `questionnaire.docx` | Background, start/end time and mass per task, 8 ratings (1-5), 6 short answers |
| `outputs/assistant/conversation-<time>.md` / `.jsonl` | **One per uploaded part.** Every user message (`answer`), every assistant reply (`question`), setup and study inputs (`spec`), result and explanation, saved after every turn |
| `outputs/assistant/<time>/` | One folder per finished search: `study_spec.json`, `result.json`, `explanation.txt`, `decision_log.*` |
| `outputs/pydiscovery/<time>/` | One folder per search run from the setup card without the chat (added 2026-12-01, after P1): `study_spec.json`, `prediction.json`, `result.json`, `setup.txt`, `verdict.txt` |
| `outputs/assistant/handoff_log-*` | Only if the assistant tried to switch to ANSYS (not available on his Mac) |
| `spend.csv` | Cost ledger. Since 2026-12-01 the session's row is written after every assistant turn. In P1's build it was added only when the app was stopped with Control + C, so his was missing |

Match each questionnaire comment to the conversation by task and time. The file names carry the start time of each upload, and section B gives his clock times.

## Reference: the same tasks in the dry run (2026-11-28, Windows, clean env)

| | Task 1 | Task 2 |
| --- | --- | --- |
| Turns to a result | 5 | 8 |
| Baseline mass | 0.2512 kg (fails SF 1.5: 1.42) | already feasible |
| Recommended | 0.2307 kg (-8 %), SF 1.57 | 0.072 kg (-20 %), SF 1.71, aluminium 6061-T6, SF 1.5 |
| Cost | $0.0024 | $0.0029 |

His numbers can differ (the model is not deterministic, and his answers differ).

## Known issues: do not count these as new findings

- **Reset keeps the previous part's results.** The instructions tell him to restart the app between tasks instead.
- **Yes/No quick replies** can appear under open questions (team GUI, reported to Jack/Arin on 11-26).
- On the ANSYS path, `done.table` is never shown in Variations (cannot happen here: no ANSYS).
- Seen in the dry run:
  - in Task 2 the assistant **asked about the material twice**;
  - the Task 2 explanation said "the weight saving was not needed to meet the limits", which is an odd sentence;
  - in Task 1 it suggested **aluminium although he said steel**, before asking to confirm steel.

  If P1 comments on these, they confirm the dry-run observations. Count them as confirmed, not as new.
- Without ANSYS, a request the fast search cannot do (another material such as titanium, or a part outside the known families) ends with "ANSYS is not installed on this computer ...". The session resets, and he has to upload again.

## Suggested analysis

1. **Completion and time per task** (section B), and the number of turns in each conversation log.
2. **Ratings** (section C): with one tester, report the raw scores per item, no averages across items. Items 2-3 are about the questions, 4-6 about understanding and trust, 7 about the hand-over to CAD, and 1 and 8 about overall ease.
3. **Short answers** (section D): code each into problem / wish / praise, link each to the conversation turn it refers to, and mark it new or known (list above).
4. **Task 2 specifically:** did he understand every question? Which safety factor did he pick, and did the assistant explain its 1.5 suggestion?
