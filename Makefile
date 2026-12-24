# Granthakosha pipeline (works with GNU make or mingw32-make on Windows).
# Targets: harvest build index export all status
PY ?= python
export PYTHONUTF8=1

.PHONY: harvest normalize dedupe validate text layers index export build all status

harvest:
	$(PY) pipeline/harvest_ia.py

normalize:
	$(PY) pipeline/normalize.py

dedupe:
	$(PY) pipeline/dedupe.py

validate:
	$(PY) pipeline/validate.py

text:
	$(PY) pipeline/fetch_text.py

layers:
	$(PY) pipeline/ingest_layers.py

index:
	$(PY) pipeline/index.py

export:
	$(PY) pipeline/export.py

build: normalize dedupe layers validate

all: harvest build text index export

status:
	./run.sh status
