# video-to-agent-engine

A procedure plus deterministic helper scripts for turning a video you have
permission to use into a proposed agent skill. This repository is not a
one-command engine: `/watch`, Gemini upload, and the target skill build are
host-agent or provider work.

## Default working method (non-negotiable)

1. **TDD first.** Write the failing test before the implementation. Red,
   green, refactor. No exceptions for "simple" code.
2. **Frames before readers.** `scripts/frames.py` extracts the evidence set and
   refuses to produce a manifest with a hole. Reader notes then cite real frame
   files. Never estimate a timestamp as `i / fps`.
3. **Chunk long videos.** ~10-minute chunks, one reading per chunk, so
   per-second density never degrades with length.
4. **Two readers when both are configured.** Reader A is a host `/watch` run;
   Reader B is Gemini. A local file uploaded to Gemini leaves the machine.
5. **Council and QA gates advise a human.** Pinned free models review the work;
   a model verdict is not proof and does not replace review.
6. **Free models only.** `scripts/free_models.py` refuses any model missing
   from the catalogue or not exactly $0 on prompt and completion. Unknown means
   paid. If a pinned ID disappears, the gate fails closed.
7. **Provenance ships.** A proposed skill carries its own SPEC.md and notes/.

## Offline and network

The default `pytest` suite is offline. It injects the checked-in catalogue
snapshot (`tests/fixtures/openrouter-models.json`), so it never fetches or reads
the live cache. The live OpenRouter check is marked `network`, excluded from the
default run, and executed by `make verify-network`. The repository as a whole is
not offline: Reader B, the council runner, yt-dlp, and optional model downloads
use the network when you invoke them.

## Layout

```
skills/video-to-agent/  SKILL.md (procedure) + scripts/ (helpers)
tests/                  offline pytest suite + catalogue fixture
contracts/              exact inputs/outputs/checks for frames, coverage, council, qa
map/PIPELINE.md         frames -> readers -> notes -> SPEC -> build -> QA + effects
_tools/                 links.py, index.py, coverage_walk.py, frames_walk.py, doctor.py
models.json, MODELS.md  pinned roster, prices, verification date
```

## Commands

```bash
make venv             # create .venv, install requirements-dev.txt
make verify           # ruff, offline pytest, coverage + frames walk, compileall, links, index
make verify-network   # live OpenRouter catalogue check
make frames           # extract every decoded frame from the case-study clip
make frames-check     # verify the checked-in sampled manifest has no holes at its rate
make doctor           # python, ffmpeg, ffprobe, yt-dlp, opencode
```

## Hard rules

- Runtime scripts remain Python 3.9-compatible; CI tests 3.9 and 3.13. The
  security-audited test path is Python 3.10+ (pytest 9; the 3.9 pin is legacy).
- Never commit keys. Keep `GEMINI_API_KEY`/`OPENROUTER_API_KEY` in the
  environment or user config, never in the repository.
- Never add assistant attribution to commits, files or releases: no
  `Generated with ...` footer and no `Co-Authored-By` naming an AI vendor.
  `make attribution` checks every commit reachable from `HEAD`.
- Timestamps from vision models are reconstructions. The reconciler deletes
  them; exact on-screen strings win. Frame timestamps come from `frames.py`,
  which measures them from ffmpeg output.
- The extractor must never seek. `-ss`/`-t`/`-to` break the one-to-one mapping
  between `showinfo` lines and written files, and a test asserts their absence.
- SINGLE SOURCE claims fail loudly. OPEN QUESTIONS get asked, never guessed.
- Do not call the pipeline fully local or zero cost; remote readers and quotas change.
