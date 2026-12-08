# Pipeline map

The repository implements the deterministic parts (chunk planning, coverage
arithmetic, local transcription, free-model guard, council plumbing, QA
arithmetic). The reading and building steps run in a host agent or a provider.
Nothing here is a single command that executes the whole chain.

```
source video/URL
   |
   +-- Stage 0  coverage.py plan ------------ ffprobe, local
   |
   +-- Reader A (host /watch) --------------- local frames/transcript;
   |     |                                    host-dependent network use
   |     +-- whisper_local.py (fallback) ---- local ASR; weights may download
   |
   +-- Reader B (gemini_review.py) ---------- Google; URL fetched remotely,
   |     |                                    local FILE UPLOADED to Google
   |     +-- notes/gemini-pass-*.md
   |
   +-- notes/claude-pass-*.md + gemini-pass-*.md
   |     |
   |     +-- council.py ---------------------- OpenRouter; prompts leave machine;
   |     |                                    $0 guard; model availability gate
   |     |
   |     +-- SPEC.md (human reconciliation) -- CONFIRMED / SINGLE SOURCE / CONFLICT
   |           |
   |           +-- coverage.py audit -------- gap arithmetic; no interpretation
   |           |
   |           +-- build target skill ------- host agent work; TDD
   |           |
   |           +-- qa_council.py ------------ OpenRouter; SPEC + artifact text leave
   |                 |                        machine; $0 guard
   |                 +-- human review -> run once -> install
```

## Stage effects

| Stage | Runs where | What leaves the machine | Cost | Availability risk |
|---|---|---|---|---|
| `coverage.py plan` | Local | Nothing | $0 | `ffprobe` must exist; URL hosts must be reachable by the host tool |
| Reader A `/watch` | Host agent | Host-dependent; inspect it | Host-dependent | Host skill may be absent |
| `whisper_local.py` | Local | Audio stays local; model weights may download on first use | $0 API | No backend installed → exit |
| Reader B URL | Google | The URL, fetched by Google | Gemini free tier/quota | 429/404/503 → chain falls forward, then sample fails |
| Reader B local file | Google | The file itself is uploaded to Google Files | Gemini free tier/quota | Same chain, plus upload time |
| `council.py` | OpenRouter + upstream providers | Query/notes text | $0 only if every pinned model passes the guard | Any pinned ID missing/paid → fail closed |
| SPEC reconciliation | Human/host agent | Nothing by itself | Human time | Judgment, not a model call |
| `coverage.py audit` | Local | Nothing | $0 | Arithmetic only; does not prove interpretation |
| Target skill build | Host agent | Whatever the agent chooses | Host-dependent | Not bundled; human must review |
| `qa_council.py` | OpenRouter + upstream providers | SPEC + artifact text (≤60k chars/reviewer) | $0 only if every pinned model passes the guard | Any reviewer model missing/paid → fail closed |

## What is not bundled

- `/watch` (Reader A) is a host-agent skill, not a script here.
- The Gemini reader is a thin client; Google's model and retention terms apply.
- The target-skill build is a procedure in `skills/video-to-agent/SKILL.md`, not
  an executor.
- The local Stage 2b `video-shots` reader is not ported. The uncommitted local
  patch hardcodes `~/.claude/skills/video-shots`, so it is not portable. The
  patch is preserved as evidence outside this repository; no external reader is
  required for the default path.

## Reading the diagram honestly

- "Two readers" means two pipelines, not two independent truths. A local file
  uploaded to Gemini is no longer local; a URL is read on Google's side.
- The council and QA gates are advisory. They can reject work, but their PASS
  is not a test result and not proof of correctness.
- A green `make verify` proves the offline helpers and fixtures, not a video
  run.
