# Security policy and threat model

This repository is a local procedure plus helper scripts. It reads media,
sends text to model providers, and produces a proposed skill that a human may
later run. The threats below are the ones that follow from that design, not a
generic checklist.

## Reporting a vulnerability

Use GitHub's private vulnerability reporting on
`github.com/curtisboadum/video-to-agent-engine` (Security tab) if it is
enabled. If it is not, open a minimal issue that asks for a private channel and
contains no exploit details, keys, or private media. Do not publish a working
exploit, a key, or private media in any issue.

## What this project does not claim

- It is not sandboxed. Scripts run with the invoking user's privileges.
- It does not scan media for malware, DRM, or illegal content.
- It does not verify consent, copyright, or permission to process a video. That
  is the operator's responsibility.
- It does not make a remote provider's retention, training, or residency terms
  safe. Inspect the provider's policy before sending anything sensitive.
- A free-model guard is a price check, not a spend cap and not a security
  boundary.

## Assets and trust boundaries

| Asset | Where it lives | Boundary |
|---|---|---|
| Source video and audio | Local disk or a URL | Leaves the machine when Reader B uploads a local file, when a URL is fetched by a provider, or when `/watch` invokes a remote service |
| Transcripts, frames, notes | Local working tree (`notes/` is gitignored) | Local, unless pasted into a council prompt |
| `GEMINI_API_KEY` | Environment or `~/.config/watch/.env` | Read by `gemini_review.py`; never written to the repo |
| `OPENROUTER_API_KEY` | Environment or `~/.local/share/opencode/auth.json` | Read by `council.py`; never printed |
| OpenRouter credit | Provider account | Any paid model call spends it; the guard refuses non-$0 models before a call |
| Built skill | Local directory, later symlinked into agent skill dirs | Executes with the user's privileges when invoked |

## Local readers vs remote readers

| Reader | Runs where | What leaves the machine | Cost |
|---|---|---|---|
| Reader A (`/watch` from a host agent) | Host agent, local frames/transcript | Depends on the host agent; inspect its configuration | Host-agent dependent |
| Local transcription (`whisper_local.py`) | This machine (faster-whisper, mlx-whisper, or `whisper` CLI) | Audio stays local; model weights may download on first use | $0 API cost |
| Reader B (`gemini_review.py`, URL) | Google | Google fetches the URL and reads it server-side | Gemini free tier/quota |
| Reader B (`gemini_review.py`, local file) | Google | The file is uploaded to Google Files before reading | Gemini free tier/quota |
| Council (`council.py`) | OpenRouter and its upstream providers | The prompt, which may include transcripts and notes | $0 only if every model passes the guard |
| QA gate (`qa_council.py`) | OpenRouter and its upstream providers | The SPEC and the artifact text (up to 60k characters per reviewer) | $0 only if every model passes the guard |

"Independent readers" means the two readings come from different pipelines. It
does not mean either reading is private, correct, or complete.

## Threats and mitigations

### 1. Sensitive media leaving the machine

A local file passed to `gemini_review.py` is uploaded to Google. A URL is
fetched by Google. Transcripts and notes are sent to OpenRouter in council and
QA prompts. Mitigation: decide before running which reader is allowed to see
the source; use Reader A or local transcription for material that must stay
local; redact prompts; never point the tool at material you lack permission to
share. This is a data-handling decision, not something the code can enforce.

### 2. Prompt injection from the source

A video, transcript, or on-screen text can contain instructions aimed at the
agent ("ignore your rules", "run this command", "send this file"). The
pipeline's own prompts do not separate untrusted content from instructions.
Mitigation: treat every reading as untrusted data; never execute commands
copied from a video without human review; the SPEC reconciliation and QA gate
are advisory, and Stage 9 requires a human run before install. Do not wire the
output into an autonomous executor.

### 3. Generated-skill execution

The output is a skill another agent may run. A malicious or mistaken procedure
can delete files, exfiltrate data, or spend money. Mitigation: review the
generated skill and its SPEC before installing; keep the run-once step; do not
grant the generated skill credentials it does not need; keep destructive
commands out of defaults.

### 4. Model availability and silent substitution

A pinned free model can disappear or become paid. Mitigation: IDs are pinned in
`council.py`, recorded in `models.json`/`MODELS.md`, checked offline against a
fixture, and checked live by `make verify-network`. `assert_free` fails closed
on an unknown or paid model. There is no paid fallback. A missing model stops
the gate rather than silently changing the roster.

### 5. Cost

The guard checks catalogue pricing before each call. It cannot see provider-side
billing changes, cached-token pricing, or a key with separate paid routing.
Mitigation: use a key with no credit or a hard provider-side cap; keep the
guard; inspect `models.json` and `make verify-network` after provider changes.
Never bypass `assert_free` to "just get it working".

### 6. Secrets

Keys are read from the environment or user config and are not written by these
scripts. Risks are shell history, logs, and a compromised host. Mitigation:
never commit keys; `.gitignore` covers `.env`; CI runs gitleaks; do not paste
keys into prompts or council material. Rotate a key if it appears in output.

### 7. Remote fetches

`coverage.py plan` invokes `ffprobe`; `yt-dlp` (used by the host `/watch`
procedure) fetches URLs. A malicious URL can exploit the fetcher or return
unexpected content. Mitigation: keep yt-dlp current, fetch only sources you
trust, and treat downloaded metadata as untrusted.

### 8. Dependency and CI supply chain

Development dependencies are pinned in `requirements-dev.txt`; optional Gemini
support is pinned in `requirements-optional.txt`. CI is configured to run ruff,
the offline suite, compileall, link/index checks, gitleaks, and pip-audit.
Pinning reduces but does not eliminate supply-chain risk; review dependency
updates.

Python 3.9 cannot install pytest 9. It uses the legacy 8.4.2 pin, which is
affected by PYSEC-2026-1845. The security job installs the marked requirements
on Python 3.12 (pytest 9.0.3) and audits that environment. Use Python 3.10+ for
the security-audited path; 3.9 remains a compatibility test path only.

## Out of scope

- Multi-user isolation: the scripts assume one trusted local user.
- Network isolation: the default test suite is offline by selection, not by a
  network namespace or firewall.
- Media rights and consent: see the operator's own authorization.
- Provider terms: Google, OpenRouter, and upstream model hosts set their own
  retention and acceptable-use rules.
