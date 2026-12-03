---
title: SimpleSim
emoji: 🔩
colorFrom: blue
colorTo: gray
sdk: docker
app_port: 7860
pinned: false
license: mit
short_description: AI advisor that picks lighter bracket dimensions
datasets:
- jackstev/simplesim-bracket-fea
models:
- jackstev/simplesim-bracket-surrogates
---

# SimpleSim

A student opens a bracket part, confirms its setup and states a goal. A surrogate model trained on CalculiX runs shortlists designs, an engine checks the finalists, and the page explains which dimensions to change and why. Course prototype for 24-679 Designing and Prototyping AI Systems (CMU, Fall 2026).

[Code](https://github.com/jackstev-edu/SimpleSim) · [Model card](https://huggingface.co/jackstev/simplesim-bracket-surrogates) · [Dataset](https://huggingface.co/datasets/jackstev/simplesim-bracket-fea) · [Notebook](https://colab.research.google.com/github/jackstev-edu/SimpleSim/blob/main/notebooks/simplesim_surrogates.ipynb)

## Try it (about two minutes)

1. In the **Agent** window on the right, click **Use demo L-bracket**. The setup card shows the support, the 500 N load, the material and the five dimensions read from the part.
2. Click **Save and confirm setup**. Nothing is solved before you confirm.
3. Either type a goal in the chat (or pick **Reduce weight**), or open **Part setup**, then **Manual optimization**, and click **Optimize**. The first search takes about 15 seconds.
4. Read the result: the **Variations** table lists the baseline and the checked finalists, **Recommendations** says which dimensions to change and gives a verdict, and **Graphs** plots every design against the limits.
5. Try a harder case: drag the safety-factor limit in **Parameters**, set an impossible limit such as a safety factor of 50, change the load to 5000 N, or upload a `.txt` file. Each gives a plain message, not a crash.

To try another bracket, click **Open part file...** and upload a STEP file such as [T01_baseline.step](https://github.com/jackstev-edu/SimpleSim/tree/main/data/processed/formal_multifamily_v1/baseline_step), then choose the bracket family when asked.

## Good to know

- **The chat needs an OpenAI key** set as the Space secret `OPENAI_API_KEY`. Without it, or once the session budget is used up, the page says so and manual optimization keeps working.
- **One shared session.** The server keeps one open part for everyone, so two people using the Space at the same moment see each other's part. Reload and start again if the state looks unfamiliar.
- **The finalist check is not independent.** On this Space, finalists are checked by a power law fitted to the same CalculiX runs the shortlist model learned from, and the result says so. A CalculiX or ANSYS check needs local installs.
- **Demo data.** The demo part is synthetic. Uploaded files stay in the container and are gone when the Space restarts.
- The layout follows Ansys Discovery so the audience feels at home. This is a student project and is not affiliated with or endorsed by Ansys or Synopsys.

## How it is built

The Dockerfile clones the public GitHub repository at one commit, installs `requirements-demo.txt`, trains both Gaussian processes from the committed dataset, and starts `deploy/space/serve.py`, the same standard-library server as `python launch_gui.py`. To redeploy, change `SIMPLESIM_REF` in the Dockerfile to the new commit.
