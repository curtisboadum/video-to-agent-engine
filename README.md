# Video to Agent Engine

A procedure plus deterministic helper scripts for turning a video you have
permission to use into a proposed agent skill. The workflow compares readings,
records what supports each claim, and carries the evidence and open questions
into the proposal.

This is not a one-command engine. The `/watch` host skill, Gemini's remote
reading, and the target skill build are host-agent or provider work; this
repository supplies the procedure, the deterministic frame extractor, the
coverage arithmetic, the local transcription helper, the free-model guard, and
the council/QA plumbing. Nothing here installs itself.

## Try the frame extractor

In native mode the extractor writes every decoded frame and a manifest that
proves the timeline has no holes. It needs FFmpeg and a video you are allowed to
use; no model, key, or network. A budgeted `--fps 1` pass reports `SAMPLED`
instead of `GAP-FREE`: sampling drops footage between samples by design, so only
a native pass may claim the picture is covered.

```sh
python3 skills/video-to-agent/scripts/frames.py extract "$VIDEO" \
  --out /tmp/frames --fps native
python3 skills/video-to-agent/scripts/frames.py verify /tmp/frames.json --check-files
```

It prints one line — `frames: N at native fps | first 0.000 s | last ... |
max gap ... | gaps 0 | GAP-FREE` — or exits non-zero with the reason it could
not. On the 60.5 s case-study clip that is **1,815 frames, first frame at
exactly 0.000 s, maximum gap 0.033 s, zero gaps** in one 1.9 s pass on the
machine in [VERIFICATION.md](VERIFICATION.md) (36 MB at 640 px).

Timestamps are measured from FFmpeg's own output for the frame it wrote, never
assumed as `i / fps`, and the command never seeks: `-ss` makes FFmpeg emit
frames it then discards, which shifts every later timestamp (measured: 61
logged frames for 60 written files). `--max-frames` is a budget assertion — it
exits rather than silently dropping the tail of a long video.

The coverage gate consumes the same manifest:

```sh
python3 skills/video-to-agent/scripts/coverage.py audit \
  --frame-manifest /tmp/frames.json --transcript notes/transcript-segments.json
```

`"mode": "exact"` means a frame covers `[t, t + interval)`, so a 100 ms hole is
reported. Passing `--frames` without `--interval` falls back to
`"mode": "tolerant"`, which treats a frame as covering ±2.5 s and under-reports
holes by construction; it survives only for the synthetic walkthrough.

A coverage check identifies missing evidence; it does not establish that anyone
looked at the frames or that an interpretation is correct.

## From video to proposed skill

1. **Gather evidence.** Split long videos into chunks and collect transcript and
   frame notes. Reader A is a host-agent `/watch` run. Reader B is Gemini: a URL
   is fetched on Google's side; **a local file is uploaded to Google and leaves
   this machine**. Both are optional, and they are independent only when both
   are configured.
2. **Reconcile the readings.** Write a `SPEC.md` that distinguishes
   corroborated claims, single-source claims, and conflicts that need review.
   Keep unresolved questions visible.
3. **Build and review.** Turn supported claims into checks for the proposed
   skill. Keep the spec and evidence notes with the result. The QA council is
   advisory; a human reviews and runs the proposal before installing anything.

See the [skill guide](skills/video-to-agent/SKILL.md) for orchestration and
prerequisites, the [command definition](commands/video-to-agent.md) for inputs,
and the [pipeline map](map/PIPELINE.md) for what runs where.

## Case study

A real 60.5 s run on the SDR phone-agent template demo: local VoiceStudio
Champion prospect, actual Cartesia agent, 61 one-fps frames, 14 captions,
coverage and a split QA verdict.

[Open the case study](https://curtisboadum.github.io/video-to-agent-engine/) ·
[source video](https://curtisboadum.github.io/sdr-voice-studio-demo/) ·
[SPEC](case-study/SPEC.md) · [coverage](case-study/coverage.json) ·
[QA](case-study/qa.json)

- Reader B was unavailable; the SPEC is SINGLE SOURCE, not corroborated.
- QA is split: one reviewer REJECT, one 10/10 PASS. The artifact check is green.
  No PASS is claimed.
- The run is one synthetic demo, not a benchmark; see the page's limits.

## Models and cost

The council uses **four free voters plus one free chairman, currently
verified** against the live OpenRouter catalogue. The pinned IDs, prices, and
verification date are in [MODELS.md](MODELS.md) and
[models.json](models.json). Every model passes a $0/$0 guard before a call; an
unknown or paid model fails closed. Check the live catalogue with:

```sh
make verify-network
```

Free-tier quotas, rate limits, and model availability can change without
notice. The guard is a price check, not a spend cap, and this project does not
claim that a full run costs nothing. The full workflow also uses FFmpeg/ffprobe
and yt-dlp where applicable, plus the dependencies for any readers and review
stages you enable. Inspect provider data-handling and costs before enabling
remote processing, and use only sources you are authorised to share.

## Run the tests

The default suite is offline. It uses a checked-in catalogue snapshot and
excludes network tests, so `pytest -q` does not fetch the live catalogue.

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements-dev.txt
make verify            # ruff, offline pytest, coverage walk, compileall, links, index
make mutation          # remove each frame guarantee; fail if the suite still passes
make verify-network    # live OpenRouter catalogue check (separate)
```

The [test suite](tests/) covers chunk planning, exact and tolerant coverage
checks, the frame extractor (including an end-to-end extraction from a
generated clip), reader parsing, review helpers, the pinned roster, and local
transcription handling. It does not validate every video or prove the generated
skill will work without human review.

`make mutation` exists because a green suite can be green for the wrong reason.
It weakens each frame guarantee in turn — the gap tolerance, the stream map, the
hash comparison, the budget, the parser anchoring — and fails if the suite still
passes. All 12 mutations are currently killed. CI runs it, so a guarantee that
stops being tested fails the build.

[Security and threat model](SECURITY.md) · [MIT license](LICENSE)
