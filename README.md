# Healthcare ransomware disruption and recovery: a source-backed analysis of 24 incidents

Course final project (cybersecurity). We read what public reports say about how ransomware
disrupted 24 healthcare delivery organisations (2020-2023), what staff did instead, what
"recovered" meant, and what the reports leave out.

**Question.** What do public reports show about how ransomware disrupts healthcare services,
how organisations recover, and what remains unclear?

**Scope.** Public records only. No hospital systems, patient records or malware. No frequency
estimates, no patient-harm inference, no entry-method reconstruction.

## Quick start

```bash
make setup        # venv + pandas, matplotlib, jupyter
make all          # download data (MD5-checked), select, verify quotes, analyse
make demo         # print one incident with quotes + the list of reporting gaps
make notebook     # open notebooks/demo.ipynb in JupyterLab (Run > Run All Cells)
```

Needs Python 3.10+ and internet for the first run (about 30 MB from Zenodo). The dataset
(Ransomware Decade v1.0.0, [doi:10.5281/zenodo.15571866](https://zenodo.org/records/15571866),
CC BY-NC-ND 4.0) is downloaded, not redistributed.

## Pipeline

| stage | script | output |
|---|---|---|
| fetch | `src/fetch_data.py` | `data/raw/` (git-ignored) |
| 1 select | `src/select_incidents.py` | `data/selected_incidents.csv`, `data/screening/candidate_order.csv`, `exclusion_log.csv` |
| 2 verify + code | `src/build_coding_table.py` | `results/claims_verified.csv`, `results/incident_table.csv` |
| 3 consistency | `src/agreement.py` | `results/agreement_summary.csv`, `results/disagreements.csv` |
| 4 analyse | `src/analyze.py` | `results/tables/`, `results/figures/`, `results/summary.json` |

Selection rule: `sector == Healthcare`, `incident-date` in 2020-2023; per year sort by
`SHA-256(uuid)` ascending; take the first six eligible records; replace ineligible/duplicate
records with the next one and log why. Eligibility decisions (manual, with reasons and evidence
URLs) are in `data/screening/screening.csv`.

`build_coding_table.py` fails if any supporting quote is not found verbatim in the cited stored
source text, so every claim can be re-checked.

## Where things are

* `data/coding/claims_coder_A.tsv` - 154 coded rows; `incidents_coded.tsv` - per-incident fields.
* `src/explore.py` - inspect one incident (`python src/explore.py H22-5`) or the gaps (`--gaps`).
* `report/` - ACM `acmart` LaTeX source (`main.tex`, `references.bib`, figures).
* `notebooks/demo.ipynb` - runnable demo.
