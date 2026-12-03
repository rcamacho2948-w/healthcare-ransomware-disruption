PY=.venv/bin/python

.PHONY: setup data select coding analyze all demo packs agreement notebook

setup:
	python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

data:
	$(PY) src/fetch_data.py

select: data
	$(PY) src/select_incidents.py

coding: select
	$(PY) src/build_coding_table.py

analyze: coding
	$(PY) src/analyze.py

all: analyze

demo: all
	$(PY) src/explore.py H22-5
	$(PY) src/explore.py --gaps

packs: select
	$(PY) src/export_evidence_pack.py --only-double-coded

# usage: make agreement B=data/coding/claims_coder_B.tsv
agreement:
	$(PY) src/agreement.py $(B)

# open the live-demo notebook (Run > Run All Cells)
notebook: all
	$(PY) -m jupyter lab notebooks/demo.ipynb
