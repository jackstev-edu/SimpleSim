# User test P2: first findings

One tester, so these are observations, not conclusions. The raw data is in this folder.
See `../../ANALYSIS-GUIDE.md` (section "Second tester (P2)") for what changed since P1.

## Session

- Tester: an engineer with 3 years of work. They run FEA a few times a year, have used ANSYS a few
  times and have optimised dimensions with a tool before. They worked on Windows, alone, with no observer,
  on 2026-12-03 (tester's clock).
- They used the package rebuilt on 2026-12-03 from `main` 3ea8ba0: the team GUI with the fitted engine,
  no ANSYS, and `gpt-6-luna`.
- Personal details were removed. The name is replaced by P2, the docx author metadata is cleared,
  and the Windows home folder is replaced by `<home>` in the `.jsonl` logs.

## Files

Three chat sessions came back, one folder each. Every folder holds the conversation
(`conversation-<time>.md` / `.jsonl`), the run's `decision_log.*`, `study_spec.json`, `result.json` and `explanation.txt`.

| Folder | Part (from `state.part`) | Session start |
|---|---|---|
| `task1-demo-part/` | `l_bracket_demo.dsco`, the app's built-in example part, **not** `bracket_A` | 22:23 |
| `task1-bracket_A/` | `bracket_A.dsco` (L-bracket v0) | 22:32 |
| `task2-bracket_B/` | `bracket_B.dsco` (gusseted L-bracket v1) | 22:35 |

`questionnaire.docx` is the filled-in questionnaire. `spend.csv` is not included because it is our ledger.
The three sessions cost **$0.0017 + $0.0016 + $0.0020 = $0.0053**.

## Results

| Task | Their times | Mass reported | Saved result |
|---|---|---|---|
| 1 | 22:13–22:21 | 0.561 kg | `task1-bracket_A`: gp-0-00279, **0.561 kg (+124 %)**, SF 5.12 vs 1.5, objective **min displacement** |
| 2 | 22:31–22:42 | 0.123 kg | `task2-bracket_B`: gp-0-00091, **0.123 kg (+37 %)**, SF 2.34 vs 2.0, Al 6061-T6, 600 N |

Both reported masses match a saved result, so P1's "no Task 1 output" problem did not happen again.
There are no `outputs/pydiscovery/` runs and no ANSYS hand-off.

The Task 2 times (22:31–22:42) overlap the `bracket_A` session (22:32–22:33). The logs do not resolve this.

Ratings (1–5): **5** on items 2, 3, 4 and 7, and **4** on items 1, 5, 6 and 8. There are no 3s (P1 gave 3 on items 3 and 4).

## Observations

1. **Task 1 optimised displacement, not mass.** The task says "as light as possible". Both Task 1 sessions
   start with "Minimize maximum displacement.", which is the text of the **"Reduce deflection"**
   quick-start button (`src/ui/index.html:2290`). The assistant took it as the objective
   and never questioned it against the task, so 0.561 kg is the result of the wrong objective. Our dry
   run with the mass objective gave 0.2307 kg. **New.** It is unclear whether this was a misclick or a choice it.
2. **Task 1 was run twice.** The first session used the built-in demo part with SF 2.0 and varied only
   arm width and hole diameter. Its replies read like button texts ("Use 2.0", "Vary only these
   dimensions…"). They then uploaded `bracket_A` and ran it again with SF 1.5 and every dimension. The tester's
   reported mass is from the second run.
3. **Task 2: "asked for lighter, got heavier" (short answer D1).** This comes from the tester's own inputs: they
   entered **600 N** on the setup card (source `user`), but the facts card says 300 N, and chose **SF 2.0**. The
   baseline then fails (SF 0.90), so the lightest safe design is 37 % heavier. The assistant said
   first that the baseline fails the limit, and the tester wrote that "the explanation helped". **New** as a
   test-design point: the facts card did not stop the tester from changing the load.
4. **"Try aluminum" after the Task 2 result** (turn 28). The material was already 6061-T6, and the assistant
   said so. It probably came from a quick reply that did not fit. This is close to the known quick-reply
   issue, but it is a different button.
5. **Setup confirmation and follow-up questions were praised** (notes, D2, D3). They liked the summary and the
   confirmation before the run, and asking follow-up questions such as "Compare to baseline".
6. **Wishes:** a side-by-side baseline vs recommended comparison without asking for it (D4), more visual
   results, and **several design options instead of one** (D6). The GUI's Recommendations tab shows a
   top 3 that may not have been opened.
7. **Trust:** they would use it to save time on trying designs (D5). They gave no trust concern, unlike P1.
