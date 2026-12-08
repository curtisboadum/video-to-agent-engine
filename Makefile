PY = $(shell if [ -x .venv/bin/python ]; then echo .venv/bin/python; else echo python3; fi)
VENV ?= .venv

.PHONY: help venv verify verify-network doctor lint test attribution coverage frames frames-check mutation compile links index artifact-check case-study clean

help:
	@echo "make venv           create .venv and install requirements-dev.txt"
	@echo "make verify         offline checks: ruff, pytest, attribution, coverage walk, frames walk, compileall, links, index"
	@echo "make attribution    reject assistant attribution in commit history"
	@echo "make verify-network live OpenRouter catalogue check (network)"
	@echo "make frames         extract every decoded frame from the case-study clip"
	@echo "make frames-check   verify the checked-in manifest proves gap-free coverage"
	@echo "make mutation       prove the frame tests fail when a guarantee is removed"
	@echo "make doctor         report python/ffmpeg/ffprobe/yt-dlp/opencode"

venv:
	python3 -m venv $(VENV)
	$(VENV)/bin/python -m pip install --upgrade pip
	$(VENV)/bin/pip install -r requirements-dev.txt

verify: lint test attribution coverage frames-check compile links index artifact-check
	@echo "verify: OK"

verify-network:
	$(PY) -m pytest -q -m network

doctor:
	$(PY) _tools/doctor.py

lint:
	$(PY) -m ruff check .

test:
	$(PY) -m pytest -q

attribution:
	$(PY) _tools/check_attribution.py --rev HEAD

coverage:
	$(PY) _tools/coverage_walk.py

frames:
	$(PY) skills/video-to-agent/scripts/frames.py extract docs/media/studio-demo.mp4 \
		--out case-study/notes/frames-native --max-width 640 \
		--manifest case-study/notes/frames-native.json
	$(PY) skills/video-to-agent/scripts/frames.py verify \
		case-study/notes/frames-native.json --check-files

frames-check:
	$(PY) _tools/frames_walk.py

# Not part of verify: it re-runs the frame suite once per mutation (~30 s) and
# tests the tests rather than the code. CI runs it so it cannot rot.
mutation:
	$(PY) _tools/mutation_check.py

compile:
	$(PY) -m compileall -q skills _tools tests

links:
	$(PY) _tools/links.py

index:
	$(PY) _tools/index.py --check

artifact-check:
	./case-study-artifact/check.sh

case-study:
	$(PY) case-study/build_page.py

clean:
	rm -rf .pytest_cache .ruff_cache
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
