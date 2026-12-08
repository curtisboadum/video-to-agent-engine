# Contract: frames

**Script:** `skills/video-to-agent/scripts/frames.py`

## What it guarantees

The union of `[t_i, t_i + interval)` over every extracted frame equals
`[0, duration)`, with no hole wider than one frame interval plus 5%. The 5% is
there because a 1/30 s time base rounds `0.0333333` to `0.033`; it is not a
budget for missing frames. The script refuses to write a manifest that cannot
show this.

## Inputs

`extract`:
- `video` — a local path readable by `ffprobe`.
- `--out DIR` — where `frame_*.jpg` are written (required).
- `--fps` — `native` (default: every decoded frame) or a positive rate such as
  `1`. Fractional rates are accepted.
- `--max-frames N` — a budget assertion, not a cap. Exceeding it exits non-zero
  before decoding. Frames are never silently dropped.
- `--max-width W` — optional downscale; the aspect ratio is preserved.
- `--quality Q` — ffmpeg `-q:v`, 2 (best) to 31 (worst). Default 2.
- `--manifest PATH` — default `<out>/../frames.json`.

`verify`:
- `manifest` — a `frames.json` written by `extract`.
- `--check-files` — also require every listed frame to exist with a matching
  SHA-256.

## Outputs

`extract` writes the frames and a manifest:

```json
{
  "schema": 1,
  "source": {"path": "...", "sha256": "...", "bytes": 1537959,
             "duration": 60.5, "declared_frame_count": 1815,
             "avg_frame_rate": 30.0},
  "extraction": {"fps": "native", "frame_interval": 0.033333,
                 "max_width": 640, "quality": 2,
                 "ffmpeg": "ffmpeg version 9.1 ...", "seek": null},
  "frames_dir": "frames",
  "frame_count": 1815,
  "frames": [{"index": 0, "time": 0.0, "file": "frame_t00m00s000.jpg",
              "bytes": 12345, "sha256": "..."}],
  "coverage": {"count": 1815, "first": 0.0, "last": 60.466667,
               "covered_end": 60.5, "max_gap": 0.033333,
               "gaps": [], "complete": true}
}
```

It prints one summary line and the manifest path. `verify` prints `frames: OK`
or one `frames: FAIL <reason>` line per problem.

## The one check

```sh
python3 skills/video-to-agent/scripts/frames.py extract docs/media/studio-demo.mp4 \
  --out /tmp/frames --fps 1 --max-width 1280
python3 skills/video-to-agent/scripts/frames.py verify /tmp/frames.json --check-files
```

Expected on the 60.5 s case-study clip: 61 frames, `first 0.000`, `last 60.000`,
`max gap 1.000`, `gaps 0`, `GAP-FREE`. `make frames-check` runs this shape
against the checked-in manifest.

## Failure modes

- `ffmpeg` or `ffprobe` missing → `SystemExit` with the install hint.
- The container declares no frame count and `--fps native` was requested →
  `SystemExit`; pass `--fps` instead of claiming full coverage.
- Decoded frames do not equal the declared count → `SystemExit`. The source may
  be damaged or variable-rate; resample with `--fps` rather than overclaim.
- `showinfo` lines do not match written files → `SystemExit`. This is the
  seek-drift detector: the timestamp-to-file mapping is the thing that would be
  wrong, so nothing is written up as evidence.
- `--max-frames` exceeded → `SystemExit` with the actual count and the ways out.
- Two frames round to the same millisecond name → `SystemExit`; the rate is too
  dense for millisecond labels.
- `verify` finds a gap, a non-monotonic time, a broken index, or a missing or
  changed file → exit 1 with every reason listed.
- A hole wider than `interval * 1.05` is a gap. A hole of exactly one interval
  is not: consecutive frames at a constant rate plus rounding must not read as
  a failure.

## Why it never seeks

`ffmpeg -ss T -i in -vf showinfo` logs frames that it then discards, so the
`showinfo` lines stop mapping one-to-one onto the files written. Measured on the
60.5 s case-study clip: `-ss 10 -i` produced 61 `pts_time` lines for 60 files.
One frame of drift is a blind spot, and a blind spot that the audit cannot see.
The command builder therefore emits no `-ss`, `-t`, or `-to`, and a test asserts
that for every rate.

## Limits

The manifest proves the timeline was *sampled* without holes. It does not prove
anyone looked at the frames, that the frames are legible, or that the
interpretation drawn from them is correct. `verify` checks arithmetic and
hashes; it is not a visual review.

`verify --check-files` resolves `frames_dir` relative to the manifest's own
directory, and a hand-edited manifest could point it elsewhere; it reads
whatever it is told to read. That is fine for a local tool with no privilege
boundary, and it is why the manifest is an artifact to verify rather than a
security control.
