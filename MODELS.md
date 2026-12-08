# Council models

Last verified against the live OpenRouter catalogue: **2026-12-08**.

The council runs four free voters and one free chairman. The IDs are pinned in
[`skills/video-to-agent/scripts/council.py`](skills/video-to-agent/scripts/council.py).
The machine-readable record is [`models.json`](models.json); offline tests read
[`tests/fixtures/openrouter-models.json`](tests/fixtures/openrouter-models.json).

| Role | Model ID | Prompt | Completion | Context |
|---|---|---|---|---|
| skeptic | `nvidia/nemotron-3.5-lightning:free` | $0 | $0 | 1,000,000 |
| engineer | `recursive/flint-v1.1:free` | $0 | $0 | 262,144 |
| teacher | `liquid/lfm-3-1.7b:free` | $0 | $0 | 262,144 |
| reader | `nvidia/nemotron-3.5-super-vl:free` | $0 | $0 | 1,000,000 |
| chairman | `nvidia/nemotron-3-ultra-550b-a55b:free` | $0 | $0 | 1,000,000 |

Prices are the strings OpenRouter returned at verification time. On 2026-12-08,
the actual `council.http_runner` returned non-empty content for all five pinned
IDs. An earlier candidate, `particle-ai/particle-1:free`, returned 429 and its
`opencode` fallback hung for 608 s; it was replaced.

## What the guard enforces

- Every council and QA call passes `free_models.assert_free` first.
- The guard refuses any model missing from the catalogue or priced above $0 on
  either prompt or completion. Unknown means paid.
- If a pinned ID disappears, the council fails closed instead of substituting a
  paid model.

## What is not guaranteed

- Free-tier availability, quotas, latency, and model behaviour can change
  without notice. A model that answered today can return 429 tomorrow.
- The catalogue is a price snapshot, not a spend cap. Provider-side free tiers
  can still impose rate limits or require an account.
- `make verify-network` checks the catalogue, not a full council run.

## Previously pinned or tested, now rejected

| Model ID | Why it was dropped |
|---|---|
| `poolside/laguna-s-2.1:free` | Absent from the live catalogue |
| `thinkingmachines/inkling:free` | Absent from the live catalogue |
| `z-ai/glm-5.2:free` | Absent from the live catalogue |
| `google/gemma-4-31b-it:free` | $0 but HTTP 429 upstream on two smoke attempts |
| `google/gemma-4-26b-a4b-it:free` | $0 but HTTP 429 upstream on two smoke attempts |
| `particle-ai/particle-1:free` | $0 but repeated HTTP 429; `opencode` fallback hung for 608 s |
| `scaledown/toolcall:free` | Requires a non-empty `tools` array; not a general voter |
