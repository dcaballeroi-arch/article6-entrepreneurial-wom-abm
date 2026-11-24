# Knowledge, Skills, and Values in an Agent-Based Model of Entrepreneurial Word of Mouth

Code, configurations and run-level outputs for the article *Knowledge, Skills, and Values in an Agent-Based Model of Entrepreneurial Word of Mouth* (Caballero Iglesia, Osorio and Pareti). **[ADD: journal, year, DOI once published]**

The model represents one entrepreneur selling to 500 networked customers over 60 months and compares eight knowledge (K), networking skills (S) and values orientation (V) profiles in a paired factorial design. The full model description follows the ODD protocol (supplementary material S1 of the article).

## Contents

| Folder | What it holds |
| --- | --- |
| `model/article6_m5_python/` | Frozen scientific model, release 0.6.0 (modules M1–M5), configurations, 252 unit tests and Spanish-language specification and verification notes in `docs/`. |
| `experiments/experiment_tools/` | Protocol, executor (v1.1), verification, analysis, figures and packaging scripts for the principal (800 runs) and sensitivity (960 runs) experiments. |
| `supplementary/` | Supplementary experiments added in revision: WOM and reputation counterfactuals, six mechanism ablations, rolling-window fatigue (20 blocks), isocost design and selection-adjusted satisfaction. Run-level CSVs in `results/`, tables in `tables/`. |

Raw outputs of the principal and sensitivity experiments (`main_20261016/`, `sensitivity_20261016/`: run archives, receipts, initial inputs and analysis) are distributed as separate archives in the data deposit. **[ADD: Zenodo record]**

## Environment

Python 3.12 with the pinned versions in `requirements.txt` (NumPy 2.3.5, NetworkX 3.5, pandas 2.2.3, Matplotlib 3.10.8). Exact reproduction of random draws requires these versions.

```bash
python3.12 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
```

## Reproduce

Model tests (about 10 s):

```bash
cd model/article6_m5_python && python -m unittest discover -s tests
```

Principal and sensitivity experiments: see `experiments/experiment_tools/README_reproducir.md`.

Supplementary experiments: run from `supplementary/`, pointing to the model with an environment variable. The verification recomputes a slice of every scenario and compares it with the archived results (about 7 min):

```bash
cd supplementary
export ARTICLE6_ROOT=$(pwd)/../model   # folder that contains article6_m5_python
python scripts/verify_supplementary_fixed.py
```

`results/verify_log_numpy2.3.5_full.txt` is the log of that check in the pinned environment: 11,736 values compared, 0 differences. Full re-runs and table builds are described in `supplementary/README_supplementary.md`.

## Seeds

For paired block r, network, market and behavioral seeds are 100000 + r, 200000 + r and 300000 + r (PCG64). Principal blocks: 1001–1100. Sensitivity and fatigue-window blocks: 201–220. Isocost blocks: 301–320. Bootstrap seed: 410001.

## License

Code: MIT License (`LICENSE`). Data and documentation: CC BY 4.0 (`LICENSE-DATA`). **[CONFIRM licenses with all authors before publishing]**

## Citation

See `CITATION.cff`.
