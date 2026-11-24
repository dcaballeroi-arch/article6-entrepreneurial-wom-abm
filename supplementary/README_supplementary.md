# Article 6 – supplementary experiments (Reviewer 2)

All scripts run on top of the unmodified package `Article_6_Experimentos_Codigo_y_Protocolo_v1_0` (model v0.6.0).
Run every script from THIS folder (the package root), pointing to the model with an environment variable:

    export ARTICLE6_ROOT=/path/to/Article_6_Experimentos_Codigo_y_Protocolo_v1_0/experiment_20261016

## Why you should repeat the runs in the pinned environment
The shipped results were generated with Python 3.12, NumPy 2.5.4 and NetworkX 3.7, not the versions the project pins
(NumPy 2.3.5, NetworkX 3.5, pandas 2.2.3, Matplotlib 3.10.8). Evidence that this does not change the numbers:
- the 252 package tests passed in that environment;
- three verification cases reproduced exactly (75, 480 and 176 transactions);
- all 72 cells of Tables 2 and 3 of manuscript v0.3 (8 profiles x 9 outcomes) were reproduced to the printed precision.
That is evidence, not proof, for the supplementary scenarios. Step 1 below settles it.

## Step 1 - verify (about 10 minutes)
    python -m venv .venv && . .venv/bin/activate
    pip install numpy==2.3.5 networkx==3.5 pandas==2.2.3 matplotlib==3.10.8
    python scripts/verify_supplementary.py          # QUICK=1 for a 4-minute slice

It recomputes blocks 1001-1003 of every scenario, block 201 of the fatigue grid and block 301 of the isocost design, and compares every value with
`results/*.csv`. Exit code 0 and "RESULT: PASS (identical)" mean the supplementary results are environment-independent and nothing else is needed.
A QUICK run in the original environment compared 3,876 values with 0 differences (`results/verify_log_numpy2.5.4_quick.txt`).

## Step 2 - only if Step 1 fails: full repeat (single core, about 2.5 hours; all steps are resumable)
    python scripts/batch.py base:100 wom_off:100 wom_off_rep_off:50 no_inflation:30 no_recovery_K:30 no_followup_V:30 K_off_delivery:30 K_off_diagnosis:30 K_off_message:30
    python scripts/fatigue_grid.py        # about 20 min
    python scripts/tx_export.py           # about 5 min
    python scripts/isocost.py             # about 17 min
Outputs go to `out/`. Then rebuild tables and documents: `python scripts/make_tables.py`, `an_sat.py`, `an_iso.py`, `build_revision.py`.
(The scripts read and write `out/` and `tables/` relative to the folder you run them from; copy `results/*.csv` to `out/` if you only want to re-analyze.)

## Contents
- `lib.py` runs one simulation from the frozen reference configuration with optional overrides.
- `batch.py` scenarios: base, wom_off, wom_off_rep_off and six mechanism ablations. `ext_fatigue.py` rolling-window fatigue (runtime patch; a window of 60 months or more equals the original model).
- `fatigue_grid.py`, `tx_export.py`, `isocost.py` (continuous capabilities by patching the `capabilities` property), `analysis.py` (contrasts, block bootstrap, seed 410001), `an_*.py`, `make_tables.py`, `build_revision.py`.
- `results/` run-level CSVs. Blocks: baseline and WOM-off 100 (1001-1100); WOM-and-reputation-off 50; ablations 30; fatigue grid 10 (201-210); transactions 30; isocost 20 (301-320). Monthly series were left out because some files were truncated when processes were interrupted.
- `tables/` all tables used in the manuscript text and the isocost ternary figure.

## Known limits
- The model code counts refusals with `r.refused is True`, which gives 0 if capability values are NumPy floats instead of Python floats. All shipped runs used Python floats; keep that when you pass custom capabilities.
- Ablations use few blocks. The referral-acquisition field was not re-derived from the code. Complexity = 0 also removes the complexity term in service errors. The isocost design assumes equal, linear costs and caps each capability at 1.0.
