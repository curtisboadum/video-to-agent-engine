# Verification

Date: 2026-12-07 (baseline); roster recheck 2026-12-08. Host: macOS, system Python
3.9.6. Worktree branch: `hardening/trust-and-evidence`, baseline `60ebc5a`.

This file records what was actually run. It does not claim a CI run: the
workflows are committed but have not executed yet.

## Baseline (before changes)

Command:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/pip install pytest ruff
.venv/bin/python -m pytest -q
```

Result: **1 failed, 72 passed** (exit 1). Exact failure:

```
FAILED tests/test_qa_council.py::TestCouncilIntegration::test_build_reviewers_uses_free_models_only
E  SystemExit: [free-models] FAIL CLOSED: 'poolside/laguna-s-2.1:free' not found in OpenRouter catalog. Unknown models are treated as paid.
```

Cause: the pinned roster named three models absent from the live catalogue
(`poolside/laguna-s-2.1:free`, `thinkingmachines/inkling:free`,
`z-ai/glm-5.2:free`). The guard failed closed, as designed; the roster was
stale.

## Red phase (new test before the fix)

Command:

```sh
.venv/bin/python -m pytest -q tests/test_roster.py
```

Result: **9 failed, 1 passed** (exit 1). Representative failure:

```
TypeError: assert_free() got an unexpected keyword argument 'catalogue_path'
```

That is the intended red: the test requires catalogue injection and the
implementation did not have it. The full log is in the review evidence folder,
not in this repository.

## Post-change checks

All commands were run from the worktree root with `.venv/bin/python` (pytest
8.4.2, ruff 0.17.6 from `requirements-dev.txt`).

| Command | Exit | Output |
|---|---|---|
| `python -m ruff check .` | 0 | `All checks passed!` |
| `python -m pytest -q` | 0 | `85 passed, 1 deselected` |
| `python -m pytest -q -m network` | 0 | `1 passed, 85 deselected` |
| `python _tools/coverage_walk.py` | 0 | `coverage-walk: OK gap 4.5-18.5 s (synthetic)` |
| `python -m compileall -q skills _tools tests` | 0 | no output |
| `python _tools/links.py` | 0 | `links: OK (15 relative links)` |
| `python _tools/index.py --check` | 0 | `index: OK (41 files, CONTEXT.md complete, no empty dirs)` |
| `python _tools/doctor.py` | 0 | python 3.9.6; ffmpeg/ffprobe 9.1; yt-dlp 2026.10.26; opencode v2.4.5; google-genai and faster-whisper not installed |
| `make verify` | 0 | runs the six offline checks above |

Negative check: a temporary tracked Markdown file with a link to a missing file
made `_tools/links.py` exit 1, and an untracked index entry made
`_tools/index.py --check` exit 1. Both tools passed again after the temporary
file was removed. The checks are not vacuous.

The default `pytest` run excludes the live catalogue test through
`pyproject.toml` (`addopts = "-m 'not network'"`). The network test lives in
`tests/test_network_catalogue.py` and is selected explicitly with `-m network`.

The exact acceptance command also passes unchanged:

```sh
python3 skills/video-to-agent/scripts/coverage.py audit \
  --duration 24 --frames '0,1,2,21,22,23'
```

Output: one gap and one exhaust window, `4.5` to `18.5`.

## Council and QA smoke (2026-12-08)

These are plumbing checks, not the case-study run.

- `council.py "Reply with exactly OK." --json`: exit 0. Four stage-1 responses,
  four peer rankings, and a chairman synthesis of 680 characters. The four
  voters and the chairman all returned non-empty content.
- `qa_council.py --spec /tmp/qa-spec.md --artifact /tmp/qa-artifact.md
  --threshold 7`: exit 1, verdict `REJECT`, two reviewers ran, one reported a
  critical issue. This is the gate rejecting a deliberately incomplete artifact,
  not a passing case study.
- No paid model was called.
- The full video-to-skill run is still pending; it needs a source video and the
  case-study artifacts.

## Dependency audit (Python 3.12)

- Created a Python 3.12.13 venv and installed `requirements-dev.txt`; the marker
  selected pytest 9.0.3.
- `pytest -q`: **85 passed, 1 deselected**.
- `pip-audit -r requirements-dev.txt`: **No known vulnerabilities found**.
- Python 3.9 remains on pytest 8.4.2 (`PYSEC-2026-1845`); the 3.9 matrix is a
  compatibility test, not the security-audited path. See the known limits.

## Roster verification

- Pinned voters: `nvidia/nemotron-3.5-lightning:free`,
  `recursive/flint-v1.1:free`, `liquid/lfm-3-1.7b:free`,
  `nvidia/nemotron-3.5-super-vl:free`.
- Pinned chairman: `nvidia/nemotron-3-ultra-550b-a55b:free`.
- All five were present at `prompt=0`, `completion=0` in the live catalogue on
  2026-12-08. The actual `council.http_runner` returned non-empty content for all
  five on that date.
- Rejected candidates: `particle-ai/particle-1:free` returned repeated HTTP 429
  and its `opencode` fallback hung for 608.2 s before returning empty; it was
  replaced. Both Gemma 4 free models returned HTTP 429 upstream on two attempts;
  `scaledown/toolcall:free` returned HTTP 400 because it requires a non-empty
  `tools` array. Details: `MODELS.md`, `models.json`.
- Offline: `tests/test_roster.py` proves the four-voter + one-chairman shape,
  $0/$0 fixture pricing, injected-catalogue operation with cache/fetch calls
  forced to fail, and fail-closed behavior when a pinned ID is removed.
- Live: `pytest -q -m network` checks the same IDs against the current public
  catalogue.

No paid model was called and no media was uploaded. The only model traffic was
minimal availability completions. The 608.2 s `opencode` fallback was a failed
free-model path, not a paid call; it is why the roster was changed.

## Case study (2026-12-08)

- Source: SDR phone-agent template demo, 60.5 s, SHA-256
  `540237fa47b58b852c873c8ebedda45dbc2a5ea6c094ac985fa23e0036ff8ca6`.
- Reader A: local frame/caption inspection; 61 one-fps frames, 14 cues.
- Reader B: Gemini attempted; 404/no sample; no media uploaded. The SPEC is
  SINGLE SOURCE.
- Coverage: no gaps, no exhaust windows.
- QA: split verdict — one reviewer REJECT (a VTT-format claim contradicted by the
  captions and the check), one reviewer 10/10 PASS. `case-study-artifact/check.sh`
  is green. No PASS is claimed.
- Page: `docs/index.html`; the page carries the source video, captions,
  transcript, SPEC, coverage, frame manifests and both reviews.
- Main: `f86fca3879df849eaa24d74ec79eb1fae60bf56c`.
- CI: run `48055497456` — success (3.9, 3.13, security, artifact check).
- Pages: run `48055497748` — success.
- Live page: <https://curtisboadum.github.io/video-to-agent-engine/> — HTTP 200,
  title “Case study — SDR phone-agent template demo”.
- Live video: HTTP 200, `video/mp4`, 1,537,959 bytes, SHA-256
  `540237fa47b58b852c873c8ebedda45dbc2a5ea6c094ac985fa23e0036ff8ca6`.
  Range `0-1023`: HTTP 206, `content-range: bytes 0-1023/1537959`.
- Live VTT: 14 cues. `/SPEC.md`, `/coverage.json`, `/qa.json`, `/SHA256SUMS` and
  the notes links return 200.
- Player (Playwright + Chrome): duration 60.5, readyState 4, 14 cues, play/pause
  works, and the only media requests are same-origin.
- Release: <https://github.com/curtisboadum/video-to-agent-engine/releases/tag/case-study-2026-12-08>
  — source video, poster, VTT, transcript, SPEC, coverage, QA, artifact zip and
  `SHA256SUMS`; all hashes verified by downloading the release assets.
- The current tree describes the source without client deployment names. The
  release artifact zip was refreshed from `f86fca3` and its `SHA256SUMS` was
  re-uploaded; the video and its hash are unchanged.
- This VERIFICATION edit is a docs-only child of `f86fca3`; the tree covered by
  the evidence is `f86fca3`.

## Known limits

- CI has run: hardening on `5b6d7e2` (run `48032886862`) and the case study on
  `6fcaf0f` (run `48053342524`), both with 3.9/3.13, security and the artifact
  check green. Pages is configured and deployed.
- "Offline" means the network test is deselected, not that the machine was
  firewalled. No network namespace was used.
- Python 3.13 was not executed locally; only 3.9.6 was run here.
- Python 3.9 installs pytest 8.4.2, which is affected by PYSEC-2026-1845. The
  security job installs the marked requirements on Python 3.12 (pytest 9.0.3)
  and audits that environment. The 3.9 matrix is a compatibility test, not the
  security-audited path.
- `requirements-optional.txt` pins `google-genai==1.47.0` (last release
  declaring Python >=3.9). It was installed and a text smoke was attempted; the
  local-video Gemini sample did not succeed, as recorded in the case-study notes.
- `make verify-network` reads the public catalogue only; it does not run a
  council completion.
- The case study is one 60.5 s synthetic demo; it is not a long-video stress
  test. The coverage walkthrough remains a separate arithmetic check.
- The Gemini local-file upload path is covered by a fake client in tests; it
  was not exercised against Google.
