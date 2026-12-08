# Context

## What this repository is

`video-to-agent-engine` is a **procedure plus deterministic helper scripts** for
turning a video you have permission to use into a proposed agent skill. It is
not a one-command engine and not a hosted service.

What the code actually does:

- plans ~10-minute chunks and probes duration with `ffprobe`;
- extracts every decoded frame at measured timestamps and refuses to write a
  manifest with a hole in it;
- audits coverage against that manifest in exact mode, where a frame covers
  `[t, t+interval)` and any hole wider than 1 ms is reported;
- transcribes audio locally through faster-whisper, mlx-whisper, or the
  `whisper` CLI;
- calls Gemini for a second reading (URL fetched by Google; a local file is
  uploaded to Google);
- runs a 4-voter + 1-chairman council over OpenRouter free models, with a
  $0/$0 guard that fails closed;
- runs an advisory QA gate over a SPEC and an artifact;
- checks the pinned roster offline against a checked-in catalogue fixture and
  live through a separate network-marked test.

What it does **not** do:

- bundle Reader A (`/watch` is a host-agent skill);
- build or install the target skill for you (that is Stage 8-10 of the skill
  procedure, run by a host agent and reviewed by a human);
- guarantee privacy, correctness, coverage, or $0 cost;
- sandbox generated skills or scan media.

## System map

```
frames.py extract -> notes/frames/ + frames.json (native gap-free; sampled marked)
        |
        +--> coverage.py audit --frame-manifest (exact gap gate)
        |
coverage.py plan -> chunks
        |
        +--> Reader A (host /watch) ---------> notes/claude-pass-*.md
        +--> whisper_local.py (fallback) ----> transcript segments
        +--> gemini_review.py (Reader B) -----> notes/gemini-pass-*.md
                                                   |
                              human reconciliation |
                                                   v
                                                SPEC.md
                                                   |
                          +------------------------+------------------+
                          v                                           v
                 build target skill (host, TDD)             qa_council.py
                          |                                  (advisory)
                          +--> run once -> human review -> install
```

Effects are catalogued in [map/PIPELINE.md](map/PIPELINE.md): which stage leaves
the machine, what it costs, and what happens when a model disappears. The
threat model is in [SECURITY.md](SECURITY.md).

## Model availability

The roster is pinned in `skills/video-to-agent/scripts/council.py`: four
distinct `:free` voters plus one distinct `:free` chairman. Prices and the
verification date are in [MODELS.md](MODELS.md) and [models.json](models.json).
The offline test suite reads
`tests/fixtures/openrouter-models.json`; `make verify-network` reads the live
catalogue. If a pinned model disappears or becomes paid, the guard exits
instead of substituting. Free-tier quotas and model availability can change.

## External readers not bundled

- `/watch` is a host-agent skill; its network behaviour depends on that host.
- The Gemini reader is a thin client over Google's API; Google's retention
  terms apply.
- The external `video-shots` shot detector is **not bundled**. Its patch
  hardcodes `~/.claude/skills/video-shots` and is not portable. Deterministic
  machine evidence is now produced natively by `frames.py` (measured frame
  timestamps, zero-gap coverage); shot-boundary and motion measurement stay out
  of scope. No external reader is required for the default path.

## File index

Every tracked file is listed here; `_tools/index.py --check` enforces it.

| Path | Role |
|---|---|
| `.github/dependabot.yml` | Weekly pip and GitHub Actions update PRs |
| `.github/workflows/ci.yml` | Offline matrix (Python 3.9/3.13) + security job |
| `.github/workflows/network.yml` | Manual, non-blocking live catalogue check |
| `.gitignore` | Ignores venv, caches, notes, env files, build output |
| `AGENTS.md` | Working method, offline/network split, hard rules |
| `CONTEXT.md` | This system map and file index |
| `LICENSE` | MIT license (unchanged) |
| `MODELS.md` | Pinned roster, prices, verification date, rejected IDs |
| `Makefile` | `venv`, `verify`, `attribution`, `verify-network`, `frames`, `frames-check`, `mutation`, `doctor` |
| `README.md` | Entry point, coverage example, test commands, claims |
| `SECURITY.md` | Threat model and reporting path |
| `VERIFICATION.md` | Baseline failure, post-change evidence, known limits |
| `_tools/check_attribution.py` | Rejects assistant attribution in commit messages, identities and trees |
| `_tools/coverage_walk.py` | Runs the documented synthetic audit and asserts 3.0-21.0 s |
| `_tools/doctor.py` | Reports python, ffmpeg, ffprobe, yt-dlp, opencode |
| `_tools/frames_walk.py` | Verifies the checked-in sampled manifest has no holes at its rate |
| `_tools/index.py` | Checks CONTEXT.md completeness and empty directories |
| `_tools/links.py` | Checks relative Markdown links resolve to tracked paths |
| `_tools/mutation_check.py` | Removes each frame guarantee in turn; fails if the suite still passes |
| `commands/video-to-agent.md` | Command definition and argument handling |
| `contracts/council.md` | Council inputs, outputs, check, failure modes |
| `contracts/coverage.md` | Coverage inputs, outputs, check, failure modes |
| `contracts/frames.md` | Extractor guarantee, manifest schema, why it never seeks |
| `contracts/qa.md` | QA gate inputs, outputs, check, failure modes |
| `map/PIPELINE.md` | Stage map with privacy, cost, and availability effects |
| `models.json` | Machine-readable pinned roster and rejected candidates |
| `pyproject.toml` | Pytest `network` marker, default exclusion, ruff config |
| `requirements-dev.txt` | Pinned pytest and ruff |
| `requirements-optional.txt` | Pinned google-genai for local-file Gemini upload |
| `skills/video-to-agent/SKILL.md` | The procedure (Stages 0-10) and limits |
| `skills/video-to-agent/scripts/council.py` | 3-stage council, pinned roster, guard |
| `skills/video-to-agent/scripts/coverage.py` | Chunk planning and exact/tolerant coverage audit |
| `skills/video-to-agent/scripts/frames.py` | Deterministic frame extraction (native is gap-free) and manifest verification |
| `skills/video-to-agent/scripts/free_models.py` | $0 guard and catalogue injection |
| `skills/video-to-agent/scripts/gemini_review.py` | Reader B client (URL or upload) |
| `skills/video-to-agent/scripts/qa_council.py` | Advisory QA gate over SPEC + artifact |
| `skills/video-to-agent/scripts/whisper_local.py` | Local ASR backend selection |
| `tests/fixtures/openrouter-models.json` | Checked-in catalogue snapshot for offline tests |
| `tests/test_attribution_guard.py` | Guard detection: trailers, identities, file content, ranges |
| `tests/test_council.py` | Personas, ranking parse, aggregation, stubbed stages |
| `tests/test_coverage.py` | Chunk plan and coverage arithmetic, exact vs tolerant |
| `tests/test_frames.py` | Extractor: measured timestamps, gap arithmetic, budget refusal, real ffmpeg run |
| `tests/test_free_models.py` | Pricing guard behavior |
| `tests/test_gemini_review.py` | Key resolution, chain fallback, upload routing |
| `tests/test_network_catalogue.py` | Live catalogue check (`network` marker) |
| `tests/test_qa_council.py` | Verdict parsing, gate arithmetic, offline reviewers |
| `tests/test_roster.py` | Roster shape and catalogue injection |
| `tests/test_whisper_local.py` | Backend selection, VTT parsing, dispatch |
| `docs/` | Static case-study page, published media, notes, SPEC/QA and hashes |
| `case-study/` | Run artifacts: SPEC, coverage, QA, notes, frames, page builder |
| `case-study-artifact/` | Self-contained review bundle: media, SPEC, notes, frames, check.sh |
| `.github/workflows/pages.yml` | Deploys docs/ to GitHub Pages |

## Quick commands

```sh
make venv
make verify
make attribution
make verify-network
make frames
make frames-check
make doctor
make case-study
```
