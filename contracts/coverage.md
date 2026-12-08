# Contract: coverage

**Script:** `skills/video-to-agent/scripts/coverage.py`

## Inputs

`plan`:
- `source` — a local path or URL accepted by `ffprobe`.
- `--chunk-seconds` — positive integer, default 600.

`audit`:
- `--duration` — positive float, seconds.
- `--frames` — optional comma-separated float timestamps, seconds.
- `--transcript` — optional JSON file: `[{"start": float, "end": float, "text": str}, ...]`.
- Tolerance is fixed at 5.0 s per frame; gaps of 5.0 s or less are ignored.

## Outputs

`plan` prints a JSON array of contiguous chunks:
`[{"index": int, "start": float, "end": float}, ...]`, starting at 0 and ending
at the probed duration.

`audit` prints:
```json
{"gaps": [{"start": 4.5, "end": 18.5}],
 "exhaust_windows": [{"start": 4.5, "end": 18.5}]}
```
Gaps are uncovered ranges longer than 5 s. Exhaust windows are gaps of at least
10 s, split into runs of at most 600 s. A frame covers ±2.5 s around its
timestamp; a transcript segment covers `[start, end]`.

## The one check

```sh
python3 skills/video-to-agent/scripts/coverage.py audit \
  --duration 24 --frames '0,1,2,21,22,23'
```

Expected: exactly one gap and one exhaust window, `4.5` to `18.5`. `make
verify` runs this through `_tools/coverage_walk.py`, which fails on any other
result.

## Failure modes

- `ffprobe` missing, unreadable file, or non-numeric duration → `SystemExit`
  with the probe error; no partial plan.
- Duration ≤ 0 in `plan_chunks` → `ValueError`.
- Malformed transcript JSON or a missing `start`/`end` key → the script raises;
  it does not silently drop malformed segments. A segment with `end <= start`
  is ignored by the interval filter and therefore covers nothing.
- Frames beyond the duration are merged; they cannot extend the covered range
  past `duration`.
- The audit proves coverage by frames or transcript, not that either was read
  correctly. A gap of exactly 5.0 s is not reported.

## Limits

The audit is arithmetic over timestamps. It does not verify that a frame was
actually inspected, that a transcript is accurate, or that the source video was
understood. A zero-gap result means "every second has some evidence attached",
not "no blind spots".
