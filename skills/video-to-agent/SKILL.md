---
name: video-to-agent
description: Turn a video you have permission to use into a proposed skill for human review. Two readers when both are configured (/watch host run with local frames+transcript, Gemini native read; a local file uploaded to Gemini leaves the machine), an LLM council of pinned free models cross-examines the readings into one labeled SPEC.md. Frames are extracted deterministically at measured timestamps and gated on zero gaps before any reader looks; coverage proves sampling, not interpretation. The target skill is built under TDD and gated by an advisory QA council before a human reviews and runs it. Use when the user pastes a video link and says "build this", "turn this into a skill", "learn from this video", "make an agent out of this", or wants style/retention analysis of a video.
license: MIT
---

# video-to-agent

Two readers, when both are configured, watch the same video through different
pipelines. They are wrong in different ways. The disagreement is what gets
checked. What ships is a proposed skill with its own provenance attached, for a
human to review and run.

## Inputs

- `VIDEO` — YouTube URL (yt-dlp-supported hosts work: TikTok, Vimeo, Loom...)
  or a local file path.
- `GOAL` (ask if missing) — reusable workflow skill? knowledge capture?
  style clone? All three is valid.

## Stage 0 — Scope before spending anything

1. Probe duration:
   ```bash
   python3 "$SKILL_DIR/scripts/coverage.py" plan "$VIDEO"
   ```
   (`$SKILL_DIR` = this skill's folder; scripts live in `scripts/`)
2. Plan chunks: videos over 20 minutes are processed as ~10-minute chunks.
   NEVER scan a long video in one pass — density degrades and you create
   blind spots. One chunk per parallel subagent.
3. Ask the user for GOAL if not stated. Confirm scope window if they only
   care about part of the video.

## Stage 1 — Frame evidence (deterministic; native is gap-free)

Extract the frames yourself before any reader looks at the video. One fixed
evidence set that both readers share is easier to argue about, and it is the
only part of the evidence chain that can be checked without a model.

```bash
python3 "$SKILL_DIR/scripts/frames.py" extract "$VIDEO" \
  --out notes/frames --fps native --max-frames 4000
python3 "$SKILL_DIR/scripts/frames.py" verify notes/frames.json --check-files
```

- `--fps native` writes **every decoded frame**, so there is no interval the
  video passes through unseen. This is the default and the audit-grade set.
- `--fps 1` is the budgeted pass for long videos. It reports **`SAMPLED`**, not
  `GAP-FREE`: sampling drops footage between samples by design, so write
  "sampled at 1 fps" in the SPEC rather than implying nothing was missed.
  `--max-frames` **refuses rather than truncates** — a silent cap is how a long
  video loses its tail.
- Timestamps are measured from ffmpeg's own `showinfo` output for the frame it
  actually wrote, never assumed as `i / fps`. The extractor does not seek,
  because `-ss` makes ffmpeg emit frames it then discards and shifts every
  later timestamp (measured: 61 logged frames for 60 files).

If the command exits non-zero, there is no frame evidence to read. Fix that
before writing a SPEC; a spec over unwatched footage is void.

`--max-frames` is sized for the source: 4000 covers ~2 minutes at 30 fps. For
anything longer, prefer `--fps 1`, or plan chunks in Stage 0 and extract each
chunk from its own cut file.

The frame-by-frame reading still has to be written down by looking at the
images (`notes/reader-a-frames.md`). A manifest entry proves a frame exists; it
does not prove anyone inspected it.

## Stage 2 — Reader A (host `/watch`, local frames + transcript)

Run the host agent's `/watch` skill per chunk:

```bash
/watch "$URL" --start <chunk.start> --end <chunk.end> --detail balanced --no-whisper
```

- Talking-head content: `--detail transcript`. Terminal/code on screen:
  add `--resolution 1024`.
- `/watch` is a host-agent skill, not part of this repository. It may call a
  remote transcription API depending on its configuration; inspect that before
  treating Reader A as local. For audio that must stay on this machine, extract
  it and transcribe locally:
  ```bash
  python3 "$SKILL_DIR/scripts/whisper_local.py" <audio> --out notes/chunk-N-transcript.json
  ```
  Never use paid Whisper APIs.
- Write each chunk's six-section reading to `notes/claude-pass-chunk-N.md`
  BEFORE looking at Reader B's output. Anchoring kills independence.

The six sections: WHAT IS BEING BUILT / STACK AND PREREQUISITES / COMMANDS
AND CONFIG VERBATIM / BUILD ORDER / GOTCHAS / WHAT THE VIDEO DOES NOT SHOW.
Write UNREADABLE rather than guess. Cite frame timestamps for section 3.

## Stage 3 — Reader B (Gemini native, independent witness)

```bash
python3 "$SKILL_DIR/scripts/gemini_review.py" "$URL" \
  --start <chunk.start> --end <chunk.end> --samples 2 \
  --focus "$GOAL" --out notes/gemini-pass-chunk-N.md
```

Gemini reads Google-side with its own frames/audio — it never sees Reader A's
frames. For a URL, Google fetches it directly. **For a local file, the file is
uploaded to Google before Gemini reads it; the media leaves this machine.**
Two samples: a claim in BOTH samples is evidence; a claim in one is the model
guessing.

If Gemini quota is spent: proceed with Reader A alone, mark the whole
spec SINGLE SOURCE, say so to the user.

## Stage 4 — LLM Council cross-examination

```bash
python3 "$SKILL_DIR/scripts/council.py" \
  --file notes/claude-pass-chunk-N.md "Reconcile this video reading against the goal: $GOAL"
```

Four free-model personas (skeptic/engineer/teacher/reader) answer
independently, rank each other anonymized, and a free chairman (Nemotron 3
Ultra) synthesizes. The roster is pinned in `council.py` and recorded in
`MODELS.md`/`models.json`. Every model passes the free-pricing guard before a
call. The guard refuses any model not verifiably $0/$0 in the catalogue and
fails closed if a pinned ID disappears; free-tier quotas and model availability
can still change.

Check the roster before a long run:
```bash
pytest -q -m network   # live OpenRouter catalogue check
```

## Stage 5 — Reconcile into SPEC.md

Merge all readings into ONE `SPEC.md` where every line carries a label:

- **CONFIRMED** — two+ independent readings agree. Build on it.
- **SINGLE SOURCE** — one reading only. Keep it, label it, name the source.
- **CONFLICT** — do not average. List both versions, go back to the specific
  frames yourself, record what you saw.

Rules: delete every timestamp/duration/count (vision models have no clock);
keep exact strings literal; flag the archetype trap (a step that reads like
generic documentation came from training data, not this video); end with an
OPEN QUESTIONS list — it is the most valuable artifact in the system.

## Stage 6 — Coverage audit (gap gate)

Exact mode reads the manifest the extractor wrote, so the interval and the
duration are measured rather than typed in by hand:

```bash
python3 "$SKILL_DIR/scripts/coverage.py" audit \
  --frame-manifest notes/frames.json \
  --transcript notes/transcript-segments.json
```

`"mode": "exact"` means a frame covers `[t, t + interval)`: every hole wider
than 1 ms is returned. `"mode": "tolerant"` only appears when you pass
`--frames` without `--interval`; it treats a frame as covering +/-2.5 s and
under-reports holes by construction. It is kept for the documented synthetic
walkthrough, not for gating a real run.

Any returned gap escalates to a targeted exhaust re-scan of that exact window
until the audit returns zero gaps. The audit proves the timeline was sampled;
it does not prove an interpretation. A spec written over unwatched footage is
void.

## Stage 7 — Style & retention analyst (when GOAL includes style)

From the merged timeline produce `notes/style-analysis.md`:

- Retention-curve hypothesis: where curiosity spikes/drops and WHY
  (hook structure, open loops, payoff timing) with timestamps.
- Visual grammar: pacing, transitions, motion-graphic patterns, color/type.
- Testable principles extracted from each pattern (one falsifiable claim
  per pattern).
Format output so downstream filmmaking skills (motion-builder,
editorial-collage, shot-builder) can consume it directly.

## Stage 8 — Skill forge (TDD)

Build the target skill from SPEC.md:

1. Write failing tests first (or a check.sh that fails) for every CONFIRMED
   behavior.
2. SINGLE SOURCE lines fail loudly at runtime rather than assume.
3. OPEN QUESTIONS: ask the user. Never silently guess.
4. Ship `SPEC.md` + `notes/` INSIDE the new skill — provenance travels with it.

## Stage 9 — Advisory QA gate

```bash
python3 "$SKILL_DIR/scripts/qa_council.py" --spec SPEC.md --artifact <new-skill-dir>
```

Adversarial reviewers score spec_compliance / completeness / correctness /
runnability / provenance. REJECT on critical issues, REVISE below threshold.
The verdict is advisory: reviewers see text, not a running artifact. Loop
revise->re-run up to 3 times, then escalate to the user with the diff.

## Stage 10 — Run once, review, then install

Run the proposed skill once on a real input. Fix what breaks. A human reviews
the result and its SPEC. Only then symlink into the harness skills dirs
(~/.config/opencode/skills, ~/.claude/skills, ~/.codex/skills). Report the QA
result, the run result, and the artifact list to the user.

## Failure modes

- No captions: local transcription covers audio when a backend is installed;
  say so in the spec.
- Gemini 429s everywhere: Reader A alone; whole spec marked SINGLE SOURCE.
- Readers disagree about everything: window too wide — narrow and rerun.
- yt-dlp cannot reach the video (private/auth): tell the user; no fallback.
