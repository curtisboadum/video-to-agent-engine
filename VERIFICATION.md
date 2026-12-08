# Verification

Date: 2026-12-07 (baseline); roster recheck 2026-12-08; frame extractor
2026-12-08. Host: macOS, Python 3.9.6 and 3.12.13. Worktree branch:
`hardening/trust-and-evidence`, baseline `dcd1aeb`; frame work on
`feat/gapfree-frames`, baseline `31551ff`.

History note: the commits cited below were rewritten on 2026-12-08 to remove an
assistant attribution trailer. Trees are unchanged. The SHAs in this file point
at the rewritten commits, and the CI runs cited below executed on trees
identical to those commits.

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
| `python _tools/coverage_walk.py` | 0 | `coverage-walk: OK gap 3.0-21.0 s (synthetic, exact mode)` |
| `python _tools/frames_walk.py` | 0 | `frames-walk: OK 61 frames, first 0.000 s, last 60.000 s, max gap 1.000 s, 0 gaps` |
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

The exact acceptance command:

```sh
python3 skills/video-to-agent/scripts/coverage.py audit \
  --duration 24 --frames '0,1,2,21,22,23' --interval 1
```

Output: `"mode": "exact"`, one gap and one exhaust window, `3.0` to `21.0`.

The window moved from `4.5-18.5` because the old arithmetic treated each frame as
covering ±2.5 s. Frames at 0, 1 and 2 do not cover second 3; frames at 21, 22 and
23 do not cover second 20. The previous expected value was the tolerance, not
the evidence.

## Frame extraction (2026-12-08)

New: `skills/video-to-agent/scripts/frames.py`, with `contracts/frames.md` and
`tests/test_frames.py`.

### The defect it replaces

There was no frame extractor in this repository. Frames were produced ad hoc,
and the coverage gate was arithmetic over timestamps somebody supplied by hand,
with a 5 s tolerance. Two measured problems:

1. **Seeking drifts the timestamps.** `ffmpeg -ss 10 -i in.mp4 -vf showinfo`
   logged 61 `pts_time` lines for the 60 files it wrote, on the 60.5 s
   case-study clip. Any zip of log line to file is off by one after the seek.
2. **The tolerance hid real holes.** 60 frames at 1 fps on a 60.5 s clip leaves
   `[60.0, 60.5)` uncovered. The tolerant audit reported zero gaps.

### Red phase

```sh
.venv/bin/python -m pytest tests/test_frames.py -q
```

Result: **collection error**, `ModuleNotFoundError: No module named 'frames'`.
None of the 33 tests could run.

### Green phase

| Command | Python | Exit | Output |
|---|---|---|---|
| `pytest -q` | 3.9.6 | 0 | `126 passed, 1 deselected` |
| `pytest -q` | 3.12.13 | 0 | `126 passed, 1 deselected` |
| `ruff check .` | 3.9.6 and 3.12.13 | 0 | `All checks passed!` |
| `_tools/coverage_walk.py` | 3.9.6 | 0 | `OK gap 3.0-21.0 s (synthetic)` |
| `_tools/frames_walk.py` | 3.9.6 | 0 | `OK 61 frames, first 0.000 s, 0 gaps` |
| `make verify` | 3.9.6 | 0 | lint, 126 tests, both walks, compileall, links (45), index (228 files), artifact check |
| `./case-study-artifact/check.sh` | 3.9.6 | 0 | frames, native attestation, exact coverage recompute, SPEC phrases, manifest all OK |

### Real-video proof

Command:

```sh
python3 skills/video-to-agent/scripts/frames.py extract docs/media/studio-demo.mp4 \
  --out /tmp/frames --fps native --max-frames 4000 --max-width 640
python3 skills/video-to-agent/scripts/frames.py verify /tmp/frames.json --check-files
```

Output: `frames: 1815 at native fps | first 0.000 s | last 60.467 s | max gap
0.033 s | gaps 0 | GAP-FREE`, then `frames: OK`, in 1.9 s wall clock (36 MB at
640 px). The 1 fps pass produces exactly 61 frames with the same names the
published artifact already used, so the artifact differs only where the old
naming was wrong (`frame_t00m60s.jpg` → `frame_t01m00s.jpg`; minutes now carry).

### Regenerated evidence

- `case-study/notes/frames.json` is now the extractor's manifest (schema 1) with
  per-frame hashes and a coverage block; the old file was a bare array with no
  proof attached.
- `case-study/notes/native-coverage.json` attests 1,815 decoded frames, first
  0.000 s, last 60.467 s, largest step 0.033 s, zero gaps, for the same source
  hash. The 1,815 JPEGs are not committed; `make frames` reproduces them.
- `case-study/coverage.json` is now `"mode": "exact"`.
- `case-study-artifact/check.sh` verifies the manifest, the native attestation
  and an exact coverage recompute instead of the old ±2.5 s arithmetic.

### Limits

- Only Python 3.9.6 and 3.12.13 were executed locally; CI still declares 3.9 and
  3.13, and 3.13 has not been run on this host.
- The extractor is single-file and does not chunk. Long sources need `--fps 1`
  or per-chunk cut files; `--max-frames` will refuse rather than truncate.
- A native gap-free manifest proves the decoded frames covered the stream; a
  sampled manifest proves only that its sampled timeline has no holes. Neither
  proves anyone read the frames or that the interpretation is right.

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
- Main: `63c29798d203a22e7285eeb984709e8dc7e7e048`.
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
  release artifact zip was refreshed from `63c2979` and its `SHA256SUMS` was
  re-uploaded; the video and its hash are unchanged.
- This VERIFICATION edit is a docs-only child of `63c2979`; the tree covered by
  the evidence is `63c2979`.

## Known limits

- CI has run: hardening on `d8ce724` (run `48032886862`) and the case study on
  `b2c46e5` (run `48053342524`), both with 3.9/3.13, security and the artifact
  check green. Pages is configured and deployed.
- "Offline" means the network test is deselected, not that the machine was
  firewalled. No network namespace was used.
- Python 3.13 is now executed locally: 3.13.13 via `uv`, alongside 3.9.6 and
  3.12.13. Each runs the full suite (65 frame tests, 152 total).
- Python 3.9 installs pytest 8.4.2, which is affected by PYSEC-2026-1845. The
  security job installs the marked requirements on Python 3.12 (pytest 9.0.3)
  and audits that environment. The 3.9 matrix is a compatibility test, not the
  security-audited path.
- `requirements-optional.txt` pins `google-genai==1.47.0` (last release
  declaring Python >=3.9). It was installed and a text smoke was attempted; the
  local-video Gemini sample did not succeed, as recorded in the case-study notes.
- `make verify-network` reads the public catalogue only; it does not run a
  council completion.
- The case study is one 60.5 s synthetic demo. The extractor has since been
  run against a 30-minute synthetic source (9,000 frames, 1.8 s) and a
  variable-frame-rate source with a 0.79 s hold (162 frames), both gap-free in
  native mode. Sources longer than 30 minutes and real phone footage were not
  run. The coverage walkthrough remains a separate arithmetic check.
- The Gemini local-file upload path is covered by a fake client in tests; it
  was not exercised against Google.

## Independent review round (2026-12-08)

`codex exec` reviewed the extractor on a self-contained bundle with no access to
the author's reasoning, its own clone and its own fixtures. Verdict: **REJECT**,
14 findings (recorded in the review report outside this repo). Two were
critical and are fixed here:

- `--fps N` printed `GAP-FREE` for footage it discarded. It now prints
  `SAMPLED`, and the contract, README and SKILL.md all say only a native pass
  may claim the picture is covered.
- Coverage forgave footage at both ends and accepted a container duration that
  contradicted the stream. It is now measured from the video stream's own start
  and end.

Evidence produced after the fixes, all run on this machine:

| Run | Result |
|---|---|
| Full suite, Python 3.9.6 / 3.12.13 / 3.13.13 | 152 passed, 1 deselected each |
| `make verify` | exit 0 |
| `make mutation` | 12/12 mutations killed |
| 60.5 s case-study clip, native | 1,815 frames, 0.000 s, max gap 0.033 s, 0 gaps, 1.95 s, 36 MB |
| 30 min @ 5 fps, native | 9,000 frames, 1.8 s, 0 gaps |
| VFR with a 0.79 s hold, native | 162 frames, 0 gaps |
| Audio-only tail | refused; recorded with `--allow-video-tail` |
| Single-frame source | clean refusal, no traceback |
| Fresh clone | `make verify` and `make frames` both exit 0 |

What the mutation check found: three guarantees were untested when it was first
run — hash comparison on a same-size edit, the decoder-error path, and the
manifest frame-count check. Tests were added for all three before the 12/12
result; the count mutation is now aimed at the manifest guard, because the
extraction-time check was redundant with it.
