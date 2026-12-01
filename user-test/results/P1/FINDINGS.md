# User test P1: first findings

One tester, so these are observations, not conclusions. Raw data is in this folder;
see `../../ANALYSIS-GUIDE.md` for how to analyse it.

## Session

- Tester: engineer, 3 years of work, never ran FEA, used ANSYS a few times,
  optimised dimensions by hand before. Mac, alone, no observer. Date 2026-11-29 (his clock).
- Team GUI (`launch_gui.py`), fitted engine, no ANSYS, model `gpt-6-luna`.
- Personal details removed: name replaced by P1, Mac home folder replaced by `<home>`.
  The tester agreed to share the anonymised data.

## Files

| File | What it is |
|---|---|
| `questionnaire.docx` | Filled-in questionnaire (background, task times, 8 ratings, 6 short answers) |
| `conversation-20261129-012929-950104.md` / `.jsonl` | Full Task 2 chat (decision-log format) |
| `decision_log.md` / `.jsonl` | Same session as the run's decision log |
| `study_spec.json`, `result.json`, `explanation.txt` | Spec, finalists and explanation of the Task 2 result |

## Results

| Task | Time | Finished | Mass he reported | In the saved outputs |
|---|---|---|---|---|
| 1 (`bracket_A`, L-bracket v0) | about 3 min | Y | 0.0664 kg | **No output saved** |
| 2 (`bracket_B`, gusset v1, vague request) | about 4 min | Y | 0.0717 kg | pl-0-00104: −20 % mass, SF 1.71 vs 1.5, aluminium 6061-T6, 300 N |

Ratings (1–5): 5 on items 1, 2, 5, 6, 7, 8; **3 on item 3** ("questions were easy
to answer") and **3 on item 4** ("the assistant understood my request").

## Observations

1. **Quick-reply buttons sent unfitting answers.** He mentioned it three times
   ("prompted messages were wrong… easily fixed by using the textbox"). The log shows it:
   the assistant asks "Where is the bracket held?" and gets "Use aluminum 6061" (#2),
   "Yes, use aluminum 6061" (#4), "Yes" (#8); on the setup card it gets "Use 1.5" (#25).
   The support question was asked four times (#1, #3, #5, #7) before he answered it (#10).
   This likely explains the two 3-ratings. (Quick replies are in `src/ui/index.html`.)
2. **Dimension question asked three times.** "Keep the hole diameter fixed" (#18, #20)
   was not taken as "vary all others" until he typed "every dimension except hole is ok" (#22).
3. **Task 1 output is missing.** Only one conversation and one run folder came back.
   Cause unknown (GUI Reset, a new session overwriting, or the collect script). His
   Task 1 mass (0.0664 kg) cannot be checked and does not match our own Windows
   run of Task 1 (0.2307 kg); he may have copied another value from the screen.
4. **Task 2 result matches our own run** (0.072 kg, −20 %). Every input was asked
   for, and the answer says it was estimated with a fitted model, not a real solver.
5. **Trust concern (short answer 5):** a tool like this "removes an audit loop";
   people may rely on it and its mistakes would go unchecked.
6. **Session cost not logged.** The returned `spend.csv` had no row for his session,
   so it was not uploaded.

## Follow-up, 2026-12-01

Checked against the build P1 ran (commit `6f63cd3`).

- **Task 1 output (observation 3).** Nothing in that build deletes or overwrites `outputs`: Reset removes no files,
  every conversation and run folder has its own time stamp, and the collect script copies the whole folder. The one
  way to finish a task with nothing saved was the PyDiscovery tab, which the page opened on: its Optimize button
  wrote no output, and it makes no model call. That fits both gaps (no Task 1 files, no cost row), but the log cannot
  prove it. His 0.0664 kg was not reproduced on either test part over a grid of materials, loads and limits.
  Fixed: a search run from the setup card is now saved under `outputs/pydiscovery/<time>/`
  (`tests/test_pydiscovery_server.py`).
- **Session cost (observation 6).** In his build the cost row was written only when the app stopped cleanly
  after spending something. Collecting the results while the app still ran, or closing the Terminal window,
  left no row. Fixed: the launcher now writes the session's row after every assistant turn and updates it in
  place (`SpendRow` in `src/llm.py`, `tests/test_assistant_api.py`).
- **Dimension question (observation 2).** Two causes. The quick reply under "Should the search vary all the
  other dimensions?" was again "Keep the hole diameter fixed", which does not answer a yes or no question; that was
  fixed on 2026-11-30 (quick replies answer the question that was asked). And the model did not take
  a dimension to keep as an answer about the ones to vary. Fixed: `src/assistant/dimensions.py` reads "keep X fixed",
  "all except X" and "all" from the reply in code, stores the dimensions to vary before the model answers and tells
  the model not to ask again (`tests/test_assistant_dimensions.py` replays his replies 18 and 22).
