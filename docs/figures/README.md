# Figures

Each diagram is a Mermaid source (`.mmd`, the file to edit), an editable Excalidraw scene (`.excalidraw`, open it at
excalidraw.com with File, Open) and rendered `.svg` and `.png` files. Both diagrams show the agreed final system.

## system-overview

**Figure: How a student's request becomes a verified design.** The assistant asks for every input the request leaves
out and the student confirms the setup. The path picker sends known bracket families to the fast path (a search on a
model trained from the CalculiX simulation table) and any other part to the slow path (the ANSYS agent). Fast-path
finalists are checked by CalculiX (main check) and ANSYS (cross-check). Every result is explained with a check that
each number comes from `result.json`, and every decision is logged. Colours show which team role owns each part;
arrows carry the shared contract files.

## assistant-detail

**Figure: Inside the assistant.** The front layer asks for supports, loaded faces, force and units, material, safety
factor and objective, then picks the path. On the slow path the ANSYS agent describes the part and waits for the
student's OK, solves the baseline, runs a first look to find which features matter, and asks whether to stop or go
deeper with the optiSLang optimizer. Every ANSYS solve passes the plausibility checks (reaction balance, mesh refinement,
exclusion zones around supports and the load, and the 128K-node Student limit). Colours as in the overview.

## dataset_overview and model_comparison_v1 (slide charts)

Written by `python -m scripts.final_figures` from files in the repo (nothing is retrained), 1920 x 1080 on white.
Edit the script, not the PNG files.

**Figure: Training data per bracket family.** Rows of CalculiX simulation data behind the fast path: 200 for the
L-bracket (v0), 2,048 for the gusseted L-bracket (v1) and 80 for each of Role 1's ten templates, 3,048 in total.
The axis is logarithmic. The counts are whole datasets, so they include each family's held-out rows.

**Figure: Model error on the gusseted L-bracket (v1).** Median absolute percent error against CalculiX on the 410
held-out test designs, for the power law, the Gaussian process and AutoGluon, from
`docs/model_data/l_bracket_gusset_v1_benchmark.json`. Peak stress and deflection each have their own panel.

## Not yet connected (as of 2026-11-22)

Today the fast-path finalists are checked in ANSYS only (not yet CalculiX), and the GUI runs on saved `result.json`
files rather than the live assistant.
