# Contract: QA gate

**Script:** `skills/video-to-agent/scripts/qa_council.py`

## Inputs

- `--spec PATH` — the SPEC.md the artifact must implement.
- `--artifact PATH` — a skill directory or a single file. Directories are read
  recursively for `.md`, `.py`, `.sh`, `.json`, `.yaml`, `.yml`.
- `--threshold N` — per-axis minimum, default 7.
- `reviewers` — default `DEFAULT_REVIEWERS`, two pinned free models with
  distinct adversarial personas. Tests may inject callables
  `(spec_text, artifact_text) -> verdict|None`.
- `runner`, `guard`, `catalogue_path` — as in the council contract.

## Outputs

`run_gate` returns:
```json
{"verdict": "PASS|REVISE|REJECT",
 "reason": "...",
 "reviews": [{"scores": {"spec_compliance": 9, "...": 9},
              "critical_issues": [], "notes": "...",
              "reviewer": "...", "model": "..."}]}
```
- `REJECT` if any valid review reports a non-empty critical issue.
- `REVISE` if no review is parseable, or if a majority of reviewers have any
  supplied axis below the threshold.
- `PASS` only when a majority score every supplied axis at or above threshold
  and no critical issue is reported.

The CLI exits 0 only on `PASS`, and 1 on `REVISE`/`REJECT`.

## The one check

```sh
python3 -m pytest -q tests/test_qa_council.py
```

It proves the gate arithmetic with injected reviewers: critical issue →
`REJECT`; below threshold → `REVISE`; majority above → `PASS`; unparseable →
`REVISE`. `tests/test_roster.py` proves the default reviewers resolve against
an injected $0 catalogue with no network.

## Failure modes

- All reviews unparseable or all models unavailable → `REVISE` with "all
  reviews unparseable or models unavailable". An unreadable review is a failed
  review, never a pass.
- A reviewer omits axes → only the axes present are checked; an empty score
  dict cannot pass.
- A critical issue string of `"none"`, `"n/a"`, or `""` is ignored; any other
  non-empty string rejects the artifact.
- A missing spec/artifact path → the CLI raises before any model call.
- A dead or paid reviewer model → `build_reviewers()` / `assert_free` fails
  closed before the gate runs.

## Limits

The reviewers see text, not the running artifact. They cannot prove the artifact
executes, that its dependencies exist, or that its claims trace to the video.
`PASS` means "two model personas did not find a blocking problem in the text",
not "tested and safe". Human review remains required.
